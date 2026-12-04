# /// script
# requires-python = ">=3.10"
# dependencies = ["langgraph>=0.4", "pydantic>=2"]
# ///
"""點子菜單「會一點 Python」的參考解：禁用詞、提案比較表、一次幫 3 個人挑。"""
from common import base, run

BANNED_WORDS = ["老", "胖", "醜"]  # 卡片不能出現的字


# ① 麋鹿加禁用詞：先跑原本的規則，通過了再檢查禁用詞
rule_reindeer = base.reindeer


def reindeer(s):
    out = rule_reindeer(s)
    hit = [w for w in BANNED_WORDS if w in s["card"]]
    if not out["feedback"] and hit:
        base.say("麋鹿魯道夫", f"退件：卡片出現禁用詞「{'、'.join(hit)}」")
        return {"feedback": f"卡片不能出現「{'、'.join(hit)}」"}
    return out


# ② 在 santa_pick 印出所有提案的比較表（只有第一次挑的時候印）
original_pick = base.santa_pick


def santa_pick(s):
    if not s.get("feedback"):
        print(f"\n  精靈提案比較表（預算 {s['budget']} 元，便宜的排前面）")
        for p in sorted(s["proposals"], key=lambda p: p["price"]):
            ok = "預算內" if p["price"] <= s["budget"] else f"超支 {p['price'] - s['budget']} 元"
            print(f"  - {p['elf']}：{p['gift']}，{p['price']} 元（{ok}）")
        print()
    return original_pick(s)


base.reindeer = reindeer
base.santa_pick = santa_pick

# ③ 用 for 迴圈一次幫 3 個人挑禮物（build 一次就好，重複使用）
app = base.build()
for receiver, budget in [
    ("實驗室學長，每天熬夜跑實驗，愛喝咖啡", 500),
    ("老是熬夜的室友", 300),  # 「老」會出現在描述裡，但卡片沒有，所以不會被擋
    ("喜歡貓、最近在趕論文的學妹", 400),
]:
    run(receiver, budget, app=app)
