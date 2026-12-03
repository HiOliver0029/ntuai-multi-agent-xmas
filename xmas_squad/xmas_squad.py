"""聖誕交換禮物小隊 Secret Santa Squad（NTUAI Multi-Agent 社課）

不用改任何東西，直接執行：
    uv run xmas_squad.py
  → 沒設定 MODEL 時自動進入「模擬模式」：不需要 API key，也不會連到任何 LLM。

想讓精靈真的用 LLM 思考（社團會寄 Gemini API key 給有申請的人）：
  macOS / Linux：
    export GOOGLE_API_KEY=...
    MODEL="google_genai:gemini-3.5-flash-lite" uv run --with "langchain[google-genai]" xmas_squad.py
  Windows PowerShell：
    $env:GOOGLE_API_KEY="..."; $env:MODEL="google_genai:gemini-3.5-flash-lite"
    uv run --with "langchain[google-genai]" xmas_squad.py
  （自己有 OpenAI / Anthropic key：MODEL 換成 "openai:<模型名>" / "anthropic:<模型名>"，
    套件換成 langchain[openai] / langchain[anthropic]，環境變數換成 OPENAI_API_KEY / ANTHROPIC_API_KEY）

看架構圖：
    uv run xmas_squad.py --graph

團隊分工：
  聖誕老人(拆需求) → 禮物倉庫(工具) → 精靈×3(平行提案) → 聖誕老人(挑禮物寫卡片) ⇄ 麋鹿魯道夫(審核)
"""
import operator
import os
import sys
from typing import Annotated, TypedDict

from pydantic import BaseModel, Field
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

# ════════════════ 新手可以改這裡（Lv1 練習）════════════════
RECEIVER = "實驗室學長，每天熬夜跑實驗，愛喝咖啡、喜歡貓，最近在趕論文"
BUDGET = 500  # 交換禮物預算（新台幣）

# 每個精靈 = 一個 agent。新增一行就多一個精靈平行工作（Lv2 練習）
ELVES = [
    {"name": "實用精靈", "style": "實用", "persona": "只挑每天都用得到的東西"},
    {"name": "療癒精靈", "style": "療癒", "persona": "只挑讓人放鬆紓壓的東西"},
    {"name": "搞笑精靈", "style": "有梗", "persona": "只挑讓人會心一笑的東西"},
]

# 禮物倉庫：精靈只能從這裡挑（價格由程式查表，不讓 LLM 亂報）
GIFT_SHOP = [
    {"name": "掛耳咖啡禮盒", "price": 380, "tags": ["咖啡", "熬夜", "實用"]},
    {"name": "保溫隨行杯", "price": 450, "tags": ["咖啡", "實用"]},
    {"name": "貓咪造型人體工學靠墊", "price": 890, "tags": ["貓", "熬夜", "療癒"]},
    {"name": "蒸氣熱敷眼罩", "price": 299, "tags": ["熬夜", "療癒"]},
    {"name": "貓掌紓壓捏捏樂", "price": 150, "tags": ["貓", "療癒", "有梗"]},
    {"name": "Reviewer 2 退散御守", "price": 199, "tags": ["論文", "有梗"]},
    {"name": "GPU 不要當機馬克杯", "price": 350, "tags": ["咖啡", "實驗", "有梗"]},
    {"name": "番茄鐘計時器", "price": 260, "tags": ["論文", "實用"]},
    {"name": "聖誕樹 USB 加濕器", "price": 420, "tags": ["療癒", "有梗"]},
    {"name": "滴濾咖啡入門組", "price": 1200, "tags": ["咖啡", "實用"]},
]

# 卡片祝福語：關鍵字 → 祝福（模擬模式用）
WISHES = {
    "論文": "論文順利、口試一次過",
    "實驗": "實驗一次就跑出來",
    "咖啡": "咖啡永遠喝不完",
    "貓": "天天被貓咪療癒",
    "熬夜": "今晚早點睡",
}

MAX_PICKS = 2  # 聖誕老人最多挑幾次（被退件就重挑），避免無窮迴圈
# ═══════════════════════════════════════════════════════

MODEL = os.getenv("MODEL")  # 沒設定 → 模擬模式


def say(who: str, msg: str):
    """讓每個 agent 在終端機「說話」，方便看懂誰在做事。"""
    print(f"[{who}] {msg}", flush=True)


def price_of(name: str) -> int | None:
    return next((g["price"] for g in GIFT_SHOP if g["name"] == name), None)


# ──────────── 1. 共享 state：所有 agent 共用的白板 ────────────
class State(TypedDict, total=False):
    receiver: str
    budget: int
    keywords: list[str]
    candidates: list[dict]
    proposals: Annotated[list[dict], operator.add]  # 平行精靈的提案用「串接」合併
    choice: dict
    card: str
    feedback: str
    picks: int


class ElfTask(TypedDict):
    """派給單一精靈的工作單（只包含它需要知道的東西）。"""
    elf: dict
    candidates: list[dict]
    receiver: str


# ──────────── 2. 交接格式（LLM 模式用）────────────
class Keywords(BaseModel):
    keywords: list[str] = Field(description="對方的興趣或需求關鍵字")


class ElfPick(BaseModel):
    gift: str = Field(description="必須是候選清單裡的禮物名稱，一字不差")
    reason: str = Field(description="一句話說明為什麼適合")


class SantaPick(BaseModel):
    gift: str = Field(description="必須是精靈提案裡的禮物名稱")
    card: str = Field(description="50 字以內、溫暖有趣的聖誕卡片")


def ask(schema, prompt: str):
    """呼叫 LLM。模擬模式、或 API 出錯（沒網路、rate limit…）時回傳 None，由呼叫端改用模擬邏輯。"""
    if not MODEL:
        return None
    try:
        from langchain.chat_models import init_chat_model

        model = init_chat_model(MODEL, max_retries=3)
        return model.with_structured_output(schema).invoke(prompt)
    except ImportError:
        sys.exit('找不到 langchain：請用  uv run --with "langchain[google-genai]" xmas_squad.py  執行（pip：pip install "langchain[google-genai]"）')
    except Exception as e:  # 課堂上 API 掛掉也不中斷，改用模擬結果繼續
        say("系統", f"LLM 呼叫失敗，這一步改用模擬結果（{type(e).__name__}）")
        return None


# ──────────── 3. Agents ────────────
def santa_plan(s: State):
    """聖誕老人（Orchestrator）：把對象描述拆成關鍵字。"""
    all_tags = sorted({t for g in GIFT_SHOP for t in g["tags"]})
    out = ask(Keywords, f"從這段描述挑出興趣關鍵字，只能從這些詞裡選：{all_tags}\n描述：{s['receiver']}")
    if out:
        keywords = [k for k in out.keywords if k in all_tags]
    else:  # 模擬：描述裡出現哪些標籤就用哪些
        keywords = [t for t in all_tags if t in s["receiver"]]
    say("聖誕老人", f"讀完願望，關鍵字：{'、'.join(keywords) or '（沒找到，全部都看）'}")
    return {"keywords": keywords, "picks": 0}


def gift_shop(s: State):
    """禮物倉庫（工具節點，不用 LLM）：依關鍵字找候選禮物，越相關排越前面。"""
    kw = set(s["keywords"])
    hits = [g for g in GIFT_SHOP if kw & set(g["tags"])] or list(GIFT_SHOP)
    hits.sort(key=lambda g: -len(kw & set(g["tags"])))
    say("禮物倉庫", f"找到 {len(hits)} 個候選：{'、'.join(g['name'] for g in hits)}")
    return {"candidates": hits}


def dispatch_elves(s: State):
    """平行派工：每個精靈拿到同一份候選清單，各自提案。"""
    return [Send("elf", {"elf": e, "candidates": s["candidates"], "receiver": s["receiver"]}) for e in ELVES]


def elf(task: ElfTask):
    """精靈（Worker）：只看得到自己的工作單，依自己的個性挑一個。"""
    e, cands = task["elf"], task["candidates"]
    menu = "\n".join(f"- {g['name']}（{g['price']} 元）" for g in cands)
    out = ask(ElfPick, f"你是{e['name']}，{e['persona']}。送禮對象：{task['receiver']}\n從候選清單挑一個：\n{menu}")
    if out and price_of(out.gift) is not None:
        gift, reason = out.gift, out.reason
    else:  # 模擬（或 LLM 編了倉庫裡沒有的禮物）：挑符合自己風格的第一個
        pick = next((g for g in cands if e["style"] in g["tags"]), None)
        if pick:
            gift, reason = pick["name"], f"符合「{e['style']}」路線"
        else:
            gift, reason = cands[0]["name"], f"倉庫沒有「{e['style']}」的，先挑最相關的"
    say(e["name"], f"我提案「{gift}」（{price_of(gift)} 元），{reason}")
    return {"proposals": [{"elf": e["name"], "gift": gift, "price": price_of(gift), "reason": reason}]}


def santa_pick(s: State):
    """聖誕老人：從精靈提案中挑一個並寫卡片；被退件時要依意見修改。"""
    props = s["proposals"]
    menu = "\n".join(f"- {p['gift']}（{p['price']} 元，{p['elf']}：{p['reason']}）" for p in props)
    prompt = f"你是聖誕老人。送禮對象：{s['receiver']}，預算 {s['budget']} 元。\n精靈提案：\n{menu}"
    if s.get("feedback"):
        prompt += f"\n上一次被麋鹿退件，原因：{s['feedback']}。請修正。"
    out = ask(SantaPick, prompt)
    choice = next((p for p in props if out and p["gift"] == out.gift), None)
    if choice:
        card = out.card
    else:  # 模擬：第一次太大方挑最貴的；被退件後改挑預算內最好（最貴）的
        within = [p for p in props if p["price"] <= s["budget"]]
        choice = max(within if s.get("feedback") and within else props, key=lambda p: p["price"])
        wish = "、".join([WISHES[k] for k in s["keywords"] if k in WISHES][:2]) or "新的一年一切順利"
        card = f"聖誕快樂！送你「{choice['gift']}」，祝你{wish}！"
    say("聖誕老人", f"決定送「{choice['gift']}」（{choice['price']} 元）")
    return {"choice": choice, "card": card, "picks": s.get("picks", 0) + 1}


def reindeer(s: State):
    """麋鹿魯道夫（Critic）：用程式規則審核，不靠 LLM 的感覺。"""
    c = s["choice"]
    if c["price"] > s["budget"]:
        fb = f"超出預算 {c['price'] - s['budget']} 元，請換一個"
    elif len(s["card"]) > 80:
        fb = "卡片太長了，請縮短到 80 字以內"
    else:
        fb = ""
    say("麋鹿魯道夫", "審核通過！" if not fb else f"退件：{fb}")
    return {"feedback": fb}


def after_review(s: State):
    """條件邊：通過、或聖誕老人已經挑滿次數 → 結束；否則退回重挑。"""
    if not s["feedback"] or s["picks"] >= MAX_PICKS:
        return END
    return "santa_pick"


# ──────────── 4. 組裝團隊 ────────────
def build():
    g = StateGraph(State)
    g.add_node("santa_plan", santa_plan)
    g.add_node("gift_shop", gift_shop)
    g.add_node("elf", elf)
    g.add_node("santa_pick", santa_pick)
    g.add_node("reindeer", reindeer)
    g.add_edge(START, "santa_plan")
    g.add_edge("santa_plan", "gift_shop")
    g.add_conditional_edges("gift_shop", dispatch_elves, ["elf"])
    g.add_edge("elf", "santa_pick")  # 所有精靈都提案完才輪到聖誕老人
    g.add_edge("santa_pick", "reindeer")
    g.add_conditional_edges("reindeer", after_review, ["santa_pick", END])
    return g.compile()


TREE = r"""
        *
       /o\        聖誕交換禮物小隊
      /o  \       Secret Santa Squad
     /  o o\
    /o______\
       |_|
"""

if __name__ == "__main__":
    app = build()
    if "--graph" in sys.argv:
        print(app.get_graph().draw_mermaid())
        sys.exit()
    print(TREE)
    print(f"模式：{'LLM（' + MODEL + '）' if MODEL else '模擬模式（不需 API key）'}")
    print(f"送禮對象：{RECEIVER}｜預算：{BUDGET} 元\n")
    final = app.invoke({"receiver": RECEIVER, "budget": BUDGET})
    c = final["choice"]
    print("\n" + "*" * 44)
    print(f"  禮物：{c['gift']}（{c['price']} 元，{c['elf']}提案）")
    print(f"  卡片：{final['card']}")
    print("  —— 你的神秘聖誕老人")
    if final.get("feedback"):
        print(f"  （麋鹿還有意見：{final['feedback']}）")
    print("*" * 44)
