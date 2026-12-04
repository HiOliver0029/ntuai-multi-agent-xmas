# /// script
# requires-python = ">=3.10"
# dependencies = ["langgraph>=0.4", "pydantic>=2"]
# ///
"""Lv4-C 詳解：真正的 Supervisor——讓聖誕老人自己決定這次要派哪些精靈。

原本的 dispatch_elves 是寫死的：每次都派全部精靈（workflow）。
這裡多一個 santa_assign 節點，讓 LLM 用 structured output 回傳名單，dispatch_elves 只派名單上的（agent）。
"""
from pydantic import BaseModel, Field
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from common import base, run


class Team(BaseModel):
    elves: list[str] = Field(description="這次要派出的精靈名字，只能從清單裡選，1 到 3 個")
    reason: str = Field(description="一句話說明為什麼這樣派")


class State(base.State, total=False):
    team: list[str]  # 這次被派出去的精靈


def santa_assign(s):
    names = [e["name"] for e in base.ELVES]
    menu = "\n".join(f"- {e['name']}：{e['persona']}" for e in base.ELVES)
    out = base.ask(
        Team,
        f"你是聖誕老人，要決定這次派哪些精靈去挑禮物。送禮對象：{s['receiver']}，預算 {s['budget']} 元。\n"
        f"可以派的精靈：\n{menu}\n只派真的需要的，派越多越花錢。",
    )
    team = [n for n in (out.elves if out else []) if n in names]  # LLM 亂編的名字直接丟掉
    if team:
        reason = out.reason
    else:  # 模擬：數一數預算內的候選禮物，各種風格有幾個，派最多的前 2 隻
        affordable = [g for g in s["candidates"] if g["price"] <= s["budget"]] or s["candidates"]
        count = {e["name"]: sum(e["style"] in g["tags"] for g in affordable) for e in base.ELVES}
        team = sorted(names, key=lambda n: -count[n])[:2]
        reason = "預算內候選禮物最多的兩種風格（" + "、".join(f"{n} {count[n]} 個" for n in team) + "）"
    base.say("聖誕老人", f"這次派 {'、'.join(team)}：{reason}")
    return {"team": team}


def dispatch_elves(s):
    """只派名單上的精靈。"""
    return [Send("elf", {"elf": e, "candidates": s["candidates"], "receiver": s["receiver"]})
            for e in base.ELVES if e["name"] in s["team"]]


def build():
    g = StateGraph(State)
    g.add_node("santa_plan", base.santa_plan)
    g.add_node("gift_shop", base.gift_shop)
    g.add_node("santa_assign", santa_assign)
    g.add_node("elf", base.elf)
    g.add_node("santa_pick", base.santa_pick)
    g.add_node("reindeer", base.reindeer)
    g.add_edge(START, "santa_plan")
    g.add_edge("santa_plan", "gift_shop")
    g.add_edge("gift_shop", "santa_assign")  # 新增：先決定要派誰
    g.add_conditional_edges("santa_assign", dispatch_elves, ["elf"])
    g.add_edge("elf", "santa_pick")
    g.add_edge("santa_pick", "reindeer")
    g.add_conditional_edges("reindeer", base.after_review, ["santa_pick", END])
    return g.compile()


run(app=build())
