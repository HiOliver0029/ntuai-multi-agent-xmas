# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "langgraph>=0.4",
#   "arxiv>=2.1",
#   "pydantic>=2",
# ]
# ///
"""Paper Squad：論文速讀小隊（NTUAI Multi-Agent 社課 解答版）

執行：
  uv run squad.py                                # 沒設定 MODEL → 自動模擬模式，離線看流程
  MODEL="google_genai:gemini-3.5-flash-lite" uv run --with "langchain[google-genai]" --with arxiv squad.py "研究問題"  # 先 export GOOGLE_API_KEY=...
  uv run squad.py --graph                        # 印出 Mermaid 架構圖

架構：planner(領隊) → scout(arXiv 工具) → reader×N(平行) → writer ⇄ critic(最多 2 輪) → END
"""
import json
import operator
import os
import sys
from typing import Annotated, TypedDict

from pydantic import BaseModel, Field
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

MOCK = bool(os.getenv("MOCK")) or not os.getenv("MODEL")  # 沒設定 MODEL 就自動用模擬模式
MAX_PAPERS = int(os.getenv("MAX_PAPERS", "6"))
MAX_ROUNDS = 2  # writer ⇄ critic 最多來回幾輪，避免無窮迴圈


# ───────────── 1. 共享 state：所有 agent 讀寫的「白板」 ─────────────
class Paper(TypedDict):
    id: str
    title: str
    abstract: str


class ReaderTask(TypedDict):
    """派給單一 reader 的工作單：只有問題與一篇論文。"""
    question: str
    paper: Paper


class SquadState(TypedDict, total=False):
    question: str
    queries: list[str]
    papers: list[Paper]
    notes: Annotated[list[dict], operator.add]  # reducer：平行 reader 的結果用「串接」合併
    draft: str
    feedback: str
    rounds: int


# ───────────── 2. 結構化輸出 schema：agent 之間的「交接格式」 ─────────────
class Plan(BaseModel):
    queries: list[str] = Field(description="2-3 條英文 arXiv 搜尋字串")


class Note(BaseModel):
    relevant: bool = Field(description="這篇是否和研究問題直接相關")
    method: str = Field(description="方法，一句話")
    finding: str = Field(description="主要發現，一句話，只能根據摘要")


class Review(BaseModel):
    approved: bool
    feedback: str = Field(description="不通過時，指出哪一句沒有出處或與筆記不符")


# ───────────── 3. LLM 與工具 ─────────────
class MockLLM:
    """離線假模型：API 掛掉或 rate limit 時的備案。"""

    def __init__(self, schema=None):
        self.schema = schema

    def invoke(self, prompt: str):
        if self.schema is Plan:
            return Plan(queries=["mock query A", "mock query B"])
        if self.schema is Note:
            return Note(relevant=True, method="(mock) method", finding="(mock) finding")
        if self.schema is Review:  # 第一輪故意退件，示範 critic 迴圈
            ok = "審稿意見" in prompt
            return Review(approved=ok, feedback="" if ok else "第二句沒有標出處")

        class Msg:
            content = "（mock 草稿）甲方法提升了分割表現 [mock-1]。乙方法降低標註成本 [mock-2]。"

        return Msg()


def llm(schema=None):
    if MOCK:
        return MockLLM(schema)
    from langchain.chat_models import init_chat_model

    model = init_chat_model(os.environ["MODEL"], max_retries=3)
    return model.with_structured_output(schema) if schema else model


def text_of(msg) -> str:  # 有些 provider 的 content 是 list
    c = msg.content
    return c if isinstance(c, str) else "".join(p.get("text", "") for p in c if isinstance(p, dict))


def search_arxiv(queries: list[str]) -> list[Paper]:
    if MOCK:
        return [{"id": f"mock-{i}", "title": f"Mock paper {i}", "abstract": "..."} for i in (1, 2, 3)]
    import arxiv

    client = arxiv.Client(delay_seconds=3)  # arXiv 官方建議連續呼叫間隔 3 秒
    per_q = max(1, MAX_PAPERS // len(queries)) + 1
    seen, papers = set(), []
    for q in queries:
        for r in client.results(arxiv.Search(query=q, max_results=per_q)):
            pid = r.get_short_id()
            if pid not in seen:
                seen.add(pid)
                papers.append({"id": pid, "title": r.title, "abstract": r.summary})
    return papers[:MAX_PAPERS]


# ───────────── 4. Agents（節點） ─────────────
def planner(s: SquadState):
    """Orchestrator：把研究問題拆成搜尋任務。"""
    plan = llm(Plan).invoke(f"你是研究小隊的領隊。把以下研究問題拆成 2-3 條英文 arXiv 搜尋字串：\n{s['question']}")
    return {"queries": plan.queries[:3], "rounds": 0}


def scout(s: SquadState):
    """工具節點：只呼叫 arXiv API，不需要 LLM。"""
    return {"papers": search_arxiv(s["queries"])}


# >>> TODO 1
def reader(s: ReaderTask):
    """Worker：每個 reader 只看到「一篇」論文 → context isolation。"""
    p = s["paper"]
    note = llm(Note).invoke(
        f"研究問題：{s['question']}\n"
        f"只根據下面這篇摘要做筆記，不要補充摘要以外的知識。\n"
        f"標題：{p['title']}\n摘要：{p['abstract']}"
    )
    # paper id 由程式填，不讓 LLM 抄寫，避免引用錯誤
    return {"notes": [{"paper_id": p["id"], "title": p["title"], **note.model_dump()}]}
# <<< TODO 1


# >>> TODO 2
def fan_out(s: SquadState):
    """平行派工：每篇論文各派一個 reader（map）。"""
    return [Send("reader", {"question": s["question"], "paper": p}) for p in s["papers"]]
# <<< TODO 2


def writer(s: SquadState):
    notes = [n for n in s["notes"] if n["relevant"]]
    prompt = (
        f"用繁體中文寫一段 150–250 字的 related work，主題：{s['question']}\n"
        f"每句話結尾用 [paper_id] 標出處，只能使用以下筆記：\n"
        f"{json.dumps(notes, ensure_ascii=False, indent=1)}"
    )
    if s.get("feedback"):
        prompt += f"\n\n上一版草稿：\n{s['draft']}\n審稿意見：{s['feedback']}\n請依意見修改。"
    return {"draft": text_of(llm().invoke(prompt)), "rounds": s.get("rounds", 0) + 1}


def critic(s: SquadState):
    """Evaluator：獨立檢查草稿是否有出處、是否與筆記一致。"""
    review = llm(Review).invoke(
        "你是嚴格的審稿人。逐句檢查草稿：每句是否有 [paper_id]，內容是否與該篇筆記相符。\n"
        f"筆記：{json.dumps(s['notes'], ensure_ascii=False)}\n草稿：{s['draft']}"
        + (f"\n（這是修改後的版本，上一輪審稿意見：{s['feedback']}）" if s.get("feedback") else "")
    )
    return {"feedback": "" if review.approved else review.feedback}


# >>> TODO 3
def after_critic(s: SquadState):
    """條件邊：通過或達到上限就結束，否則退回 writer。"""
    if not s["feedback"] or s["rounds"] >= MAX_ROUNDS:
        return END
    return "writer"
# <<< TODO 3


# ───────────── 5. 組裝 graph ─────────────
def build():
    g = StateGraph(SquadState)
    g.add_node("planner", planner)
    g.add_node("scout", scout)
    g.add_node("reader", reader)
    g.add_node("writer", writer)
    g.add_node("critic", critic)
    g.add_edge(START, "planner")
    g.add_edge("planner", "scout")
    g.add_conditional_edges("scout", fan_out, ["reader"])
    g.add_edge("reader", "writer")  # 所有平行 reader 完成後才進 writer（reduce）
    g.add_edge("writer", "critic")
    g.add_conditional_edges("critic", after_critic, ["writer", END])
    return g.compile()


if __name__ == "__main__":
    app = build()
    if "--graph" in sys.argv:
        print(app.get_graph().draw_mermaid())
        sys.exit()
    question = " ".join(sys.argv[1:]) or "self-supervised learning for medical image segmentation"
    final = {}
    for mode, chunk in app.stream({"question": question}, stream_mode=["updates", "values"]):
        if mode == "updates":
            for node, out in chunk.items():
                print(f"── {node:<7} 更新了 {list(out or {})}")
        else:
            final = chunk
    print(f"\n=== 找到 {len(final.get('papers', []))} 篇，審稿 {final.get('rounds')} 輪 ===")
    print(final.get("draft", ""))
    if final.get("feedback"):
        print(f"\n[未解決的審稿意見] {final['feedback']}")
