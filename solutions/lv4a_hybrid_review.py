# /// script
# requires-python = ">=3.10"
# dependencies = ["langgraph>=0.4", "pydantic>=2"]
# ///
"""Lv4-A 詳解：混合式審核——規則先擋預算和字數，通過後再請 LLM 檢查卡片語氣。

這題要接 LLM 才看得到效果：
    export GOOGLE_API_KEY=...
    MODEL="google_genai:gemini-3.5-flash-lite" uv run --with "langchain[google-genai]" lv4a_hybrid_review.py
沒有 key 也能跑：模擬模式會略過語氣檢查。
"""
from pydantic import BaseModel, Field

from common import base, run


class ToneCheck(BaseModel):
    """LLM 評審的回答格式：用 structured output 規定，程式才讀得懂。"""
    ok: bool = Field(description="三項標準都符合才是 true")
    reason: str = Field(description="不通過時，一句話說明要怎麼改")


rule_reindeer = base.reindeer  # 先把原本的規則麋鹿存起來


def reindeer(s):
    # 第一關：規則。確定、免費，能用規則擋的先擋。
    out = rule_reindeer(s)
    if out["feedback"]:
        return out

    # 第二關：LLM 當評審。給它明確的評分標準，不要只問「好不好」。
    verdict = base.ask(
        ToneCheck,
        "你是嚴格但友善的審稿麋鹿，請審核一張聖誕卡片。\n"
        f"送禮對象：{s['receiver']}\n卡片：{s['card']}\n"
        "評分標準：1) 語氣溫暖 2) 和對象的興趣或近況有關 3) 不冒犯、不油膩。",
    )
    if verdict is None:  # 模擬模式或 API 出錯
        base.say("麋鹿魯道夫", "（模擬模式：略過語氣檢查）")
        return out
    if verdict.ok:
        base.say("麋鹿魯道夫", "語氣檢查也通過！")
        return out
    base.say("麋鹿魯道夫", f"語氣退件：{verdict.reason}")
    return {"feedback": f"卡片語氣要修改：{verdict.reason}"}


base.reindeer = reindeer
run()
