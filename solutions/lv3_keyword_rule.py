# /// script
# requires-python = ">=3.10"
# dependencies = ["langgraph>=0.4", "pydantic>=2"]
# ///
"""Lv3 詳解：讓麋鹿多一條規則——卡片要提到至少一個對方的興趣關鍵字。"""
from common import base, run


def reindeer(s):
    """麋鹿魯道夫：原本的兩條規則 + 新規則（加在最後一個 elif）。"""
    c = s["choice"]
    if c["price"] > s["budget"]:
        fb = f"超出預算 {c['price'] - s['budget']} 元，請換一個"
    elif len(s["card"]) > 80:
        fb = "卡片太長了，請縮短到 80 字以內"
    # 新規則：有關鍵字、但卡片一個都沒提到 → 退件
    # （先檢查 s["keywords"] 不是空的，不然沒有關鍵字時會永遠退件）
    elif s["keywords"] and not any(k in s["card"] for k in s["keywords"]):
        fb = f"卡片沒提到對方的興趣（{'、'.join(s['keywords'])}），請加進去"
    else:
        fb = ""
    base.say("麋鹿魯道夫", "審核通過！" if not fb else f"退件：{fb}")
    return {"feedback": fb}


base.reindeer = reindeer  # 換掉主程式的麋鹿，build() 就會用新版

# 正常情況：卡片寫了「咖啡永遠喝不完」，有提到「咖啡」→ 通過
run()

# 故意違規：關鍵字只有「療癒」，但 WISHES 沒有「療癒」的祝福，
# 卡片變成「祝你新的一年一切順利」，沒提到療癒 → 被退件。
# 模擬模式的卡片是固定句型，重挑也一樣，所以會退件到上限；
# 換成 LLM 模式，聖誕老人會讀到退件原因，把「療癒」寫進卡片。
run("最近壓力很大，需要療癒", 500)
