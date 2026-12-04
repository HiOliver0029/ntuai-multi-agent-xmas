# /// script
# requires-python = ">=3.10"
# dependencies = ["langgraph>=0.4", "pydantic>=2"]
# ///
"""Lv4-B 詳解：Human-in-the-loop——麋鹿審完之後，流程暫停，等你同意才送出。

執行後終端機會問你：輸入 y 同意；輸入其他文字就是退件原因（例如「不要咖啡」）。
不想打字也可以把答案放在後面：
    uv run lv4b_human_in_the_loop.py "不要咖啡" y
"""
import operator
import sys
from typing import Annotated

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

try:
    from langgraph.checkpoint.memory import InMemorySaver
except ImportError:  # 舊版 LangGraph 叫 MemorySaver
    from langgraph.checkpoint.memory import MemorySaver as InMemorySaver

from common import base, show

MAX_ROUNDS = 4  # 麋鹿退件 + 你退件，加起來最多重挑幾次


class State(base.State, total=False):
    banned: Annotated[list[str], operator.add]  # 被你退件過的禮物，不准再挑


def santa_pick(s):
    """聖誕老人：先把你退件過的禮物拿掉，其餘跟原本一樣。"""
    banned = set(s.get("banned", []))
    props = [p for p in s["proposals"] if p["gift"] not in banned] or s["proposals"]
    return base.santa_pick({**s, "proposals": props})


def human(s):
    """你（人類審核者）：interrupt() 會讓整個流程停在這裡，等外面用 Command(resume=...) 回答。"""
    c = s["choice"]
    answer = interrupt({"gift": c["gift"], "price": c["price"], "card": s["card"],
                        "reindeer": s.get("feedback", "")})
    if answer.strip().lower() in {"y", "yes", "ok", "好", "可以"}:
        return {"feedback": ""}
    return {"feedback": f"主人退件：{answer}", "banned": [c["gift"]]}


def after_reindeer(s):
    if s["feedback"] and s["picks"] < MAX_ROUNDS:
        return "santa_pick"  # 麋鹿退件 → 重挑
    return "human"  # 麋鹿通過（或已經挑滿）→ 交給你決定


def after_human(s):
    if not s["feedback"] or s["picks"] >= MAX_ROUNDS:
        return END
    return "santa_pick"


def build():
    g = StateGraph(State)
    g.add_node("santa_plan", base.santa_plan)
    g.add_node("gift_shop", base.gift_shop)
    g.add_node("elf", base.elf)
    g.add_node("santa_pick", santa_pick)
    g.add_node("reindeer", base.reindeer)
    g.add_node("human", human)
    g.add_edge(START, "santa_plan")
    g.add_edge("santa_plan", "gift_shop")
    g.add_conditional_edges("gift_shop", base.dispatch_elves, ["elf"])
    g.add_edge("elf", "santa_pick")
    g.add_edge("santa_pick", "reindeer")
    g.add_conditional_edges("reindeer", after_reindeer, ["santa_pick", "human"])
    g.add_conditional_edges("human", after_human, ["santa_pick", END])
    # 要暫停再繼續，就得把 state 存起來：checkpointer 負責存，thread_id 是存檔名稱
    return g.compile(checkpointer=InMemorySaver())


if __name__ == "__main__":
    answers = sys.argv[1:]
    app = build()
    config = {"configurable": {"thread_id": "santa-1"}}
    app.invoke({"receiver": base.RECEIVER, "budget": base.BUDGET}, config)

    # 只要流程還沒走完（停在 human），就把問題拿出來問你，再用 Command(resume=答案) 接著跑
    while (snap := app.get_state(config)).next:
        q = snap.tasks[0].interrupts[0].value
        print(f"\n🎁 準備送出：{q['gift']}（{q['price']} 元）\n💌 卡片：{q['card']}")
        if q["reindeer"]:
            print(f"🦌 麋鹿的意見：{q['reindeer']}")
        ans = answers.pop(0) if answers else input("同意送出嗎？輸入 y 同意，或直接打退件原因：")
        base.say("你", "同意！" if ans.strip().lower() in {"y", "yes", "ok", "好", "可以"} else f"退件：{ans}")
        app.invoke(Command(resume=ans), config)

    show(app.get_state(config).values)
