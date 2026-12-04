# /// script
# requires-python = ">=3.10"
# dependencies = ["langgraph>=0.4", "pydantic>=2"]
# ///
"""Lv3 詳解：同一個對象，比較模擬模式和 LLM 模式。

模擬模式：
    uv run lv3_compare.py
兩種都跑（需要 key）：
    export GOOGLE_API_KEY=...
    MODEL="google_genai:gemini-3.5-flash-lite" uv run --with "langchain[google-genai]" lv3_compare.py
"""
from common import base, run

# 刻意用「拿鐵」「喵星人」這種同義詞：描述裡沒有出現倉庫標籤「咖啡」「貓」
RECEIVER = "每天靠拿鐵續命、養了兩隻喵星人的室友"

llm_model = base.MODEL

base.MODEL = None  # ask() 每次呼叫都會看 base.MODEL，設成 None 就是模擬模式
run(RECEIVER, 500)  # 模擬：用字串比對找關鍵字 → 找不到，只好「全部都看」

if llm_model:
    base.MODEL = llm_model
    run(RECEIVER, 500)  # LLM：看得懂「拿鐵≈咖啡」「喵星人≈貓」
else:
    print("\n要比較 LLM 模式：設定 GOOGLE_API_KEY 與 MODEL 後再跑一次（見檔案最上方說明）")
