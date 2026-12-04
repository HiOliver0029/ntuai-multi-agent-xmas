"""詳解共用工具：載入主程式 xmas_squad.py，並用跟主程式一樣的格式印出結果。

詳解的寫法是「只寫出要改的地方」：先 import 主程式，再把要改的設定或函式換掉。
這樣做有效，是因為 build() 是在被呼叫的那一刻才去拿 santa_pick、reindeer 這些名字，
所以換掉之後再 build()，圖裡用的就是新版本。
你在自己的 xmas_squad.py 裡直接改，效果完全一樣。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "xmas_squad"))
import xmas_squad as base  # noqa: E402


def show(final: dict):
    """把最後的禮物和卡片框起來印出（跟主程式一樣）。"""
    c = final["choice"]
    print("\n" + "*" * 44)
    print(f"  禮物：{c['gift']}（{c['price']} 元，{c['elf']}提案）")
    print(f"  卡片：{final['card']}")
    print("  —— 你的神秘聖誕老人")
    if final.get("feedback"):
        print(f"  （麋鹿還有意見：{final['feedback']}）")
    print("*" * 44)


def run(receiver: str | None = None, budget: int | None = None, app=None) -> dict:
    """跑一次小隊。沒給的參數就用主程式最上方的設定。"""
    receiver = receiver or base.RECEIVER
    budget = base.BUDGET if budget is None else budget
    mode = f"LLM（{base.MODEL}）" if base.MODEL else "模擬模式"
    print(f"\n===== 送禮對象：{receiver}｜預算：{budget} 元｜{mode} =====")
    final = (app or base.build()).invoke({"receiver": receiver, "budget": budget})
    show(final)
    return final
