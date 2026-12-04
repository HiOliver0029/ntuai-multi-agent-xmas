# /// script
# requires-python = ">=3.10"
# dependencies = ["langgraph>=0.4", "pydantic>=2"]
# ///
"""Lv5 詳解：全社團 Secret Santa——先隨機配對（不能抽到自己），再對每一組平行跑整個小隊。

外層 graph：抽籤 → 每一組平行跑「聖誕小隊」（Send）→ 彙整成一張表。
內層的聖誕小隊就是主程式 build() 出來的那張圖，整張圖被當成一個節點來用（subgraph）。
"""
import operator
import random
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from common import base

MEMBERS = [
    {"name": "小明", "wish": "每天熬夜跑實驗，愛喝咖啡"},
    {"name": "小華", "wish": "喜歡貓，最近壓力很大"},
    {"name": "阿德", "wish": "在趕論文，常常熬夜"},
    {"name": "小美", "wish": "喜歡有梗的小東西"},
    {"name": "凱文", "wish": "實用主義者，只要每天用得到的"},
]
BUDGET = 500
SEED = 2026  # 固定亂數種子，每次抽籤結果一樣；改成 None 就每次不同
QUIET = True  # 5 組同時跑，每個角色的發言會混在一起，先關掉


class ClubState(TypedDict, total=False):
    members: list[dict]
    budget: int
    pairs: list[dict]
    results: Annotated[list[dict], operator.add]  # 每一組平行跑完，結果用串接合併


def draw(s):
    """抽籤：洗牌到沒有人抽到自己為止（至少要 2 個人）。"""
    rng = random.Random(SEED)
    names = [m["name"] for m in s["members"]]
    while True:
        targets = names[:]
        rng.shuffle(targets)
        if all(a != b for a, b in zip(names, targets)):
            break
    wish = {m["name"]: m["wish"] for m in s["members"]}
    pairs = [{"giver": g, "receiver": r, "wish": wish[r]} for g, r in zip(names, targets)]
    print("🎲 抽籤結果：" + "、".join(f"{p['giver']}→{p['receiver']}" for p in pairs))
    return {"pairs": pairs}


def dispatch_pairs(s):
    return [Send("squad", {**p, "budget": s["budget"]}) for p in s["pairs"]]


SQUAD = base.build()  # 內層：原本的聖誕小隊


def squad(task):
    final = SQUAD.invoke({"receiver": task["wish"], "budget": task["budget"]})
    c = final["choice"]
    return {"results": [{"giver": task["giver"], "receiver": task["receiver"], "gift": c["gift"],
                         "price": c["price"], "card": final["card"], "ok": not final.get("feedback")}]}


def report(s):
    print("\n🎄 全社團交換禮物清單")
    for r in sorted(s["results"], key=lambda r: r["giver"]):
        mark = "" if r["ok"] else "（麋鹿還有意見）"
        print(f"- {r['giver']} → {r['receiver']}：{r['gift']}（{r['price']} 元）{mark}\n    {r['card']}")
    return {}


def build():
    g = StateGraph(ClubState)
    g.add_node("draw", draw)
    g.add_node("squad", squad)
    g.add_node("report", report)
    g.add_edge(START, "draw")
    g.add_conditional_edges("draw", dispatch_pairs, ["squad"])
    g.add_edge("squad", "report")  # 所有組都跑完才彙整
    g.add_edge("report", END)
    return g.compile()


if __name__ == "__main__":
    if QUIET:
        base.say = lambda who, msg: None  # 內層每個角色都透過 say() 說話，換成什麼都不做
    build().invoke({"members": MEMBERS, "budget": BUDGET})
