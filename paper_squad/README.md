# Paper Squad：論文速讀小隊

NTUAI Multi-Agent 社課教材。輸入研究問題，4 個 agent（planner、reader×N、writer、critic）加上 arXiv 工具節點，產出每句附 `[arXiv id]` 的 related work 草稿。

| 檔案 | 用途 |
| --- | --- |
| `squad_starter.py` | 課堂版，3 個 TODO 挖空 |
| `squad.py` | 解答版 |

## 執行（需要 uv）

```bash
uv run squad.py                                # 沒設定 MODEL → 模擬模式
export GOOGLE_API_KEY=...                      # 或 OPENAI_API_KEY / ANTHROPIC_API_KEY
MODEL="google_genai:gemini-3.5-flash-lite" uv run --with "langchain[google-genai]" squad.py "你的研究問題"
uv run squad.py --graph                        # 印出 Mermaid 架構圖
```

可調參數：環境變數 `MAX_PAPERS`（預設 6）、程式內 `MAX_ROUNDS`（預設 2）。

## TODO

1. `reader`：只根據一篇摘要產生 `Note`，`paper_id` 由程式填入。
2. `fan_out`：對每篇論文回傳 `Send("reader", {...})`。
3. `after_critic`：通過或達到 `MAX_ROUNDS` 回傳 `END`，否則回傳 `"writer"`。
