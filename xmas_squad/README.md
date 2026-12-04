# 聖誕交換禮物小隊 Secret Santa Squad

輸入「送禮對象描述 + 預算」，由 5 種 agent 合作挑出交換禮物並寫聖誕卡片：

聖誕老人（拆需求）→ 禮物倉庫（工具）→ 精靈 ×3（平行提案）→ 聖誕老人（挑禮物、寫卡片）⇄ 麋鹿魯道夫（審核預算）

## 直接執行（不用改任何東西）

三種方式擇一，結果相同：

| 方式 | 適合 | 指令 |
| --- | --- | --- |
| A. uv（推薦） | 上過 Module 2/3、已裝 uv | `uv run xmas_squad.py` |
| B. pip | 電腦已有 Python 3.10 以上、不想裝 uv | `pip install langgraph pydantic` 後 `python xmas_squad.py` |
| C. Colab | 不想在電腦裝任何東西、或電腦太舊 | [在 Colab 開啟 xmas_squad_colab.ipynb](https://colab.research.google.com/github/HiOliver0029/ntuai-multi-agent-xmas/blob/main/xmas_squad/xmas_squad_colab.ipynb)，由上而下按 ▶ |

第一次使用 uv 時，先安裝 uv（macOS 可用 `brew install uv`；Windows 與其他方式見 `../docs/課前準備清單.md`），並在此資料夾執行 `uv sync` 建立 `.venv`、安裝依賴：

```bash
uv sync
```

```bash
uv run xmas_squad.py            # 沒設定 MODEL → 模擬模式，不需 API key
uv run xmas_squad.py --graph    # 印出 Mermaid 架構圖
```

方式 B 的 Python 版本要 3.10 以上（`python --version` 檢查；macOS 可能要打 `python3`、`pip3`）。

預設情境會看到：聖誕老人第一次太大方挑了 890 元的靠墊 → 麋鹿以「超出預算 390 元」退件 → 改送預算內的掛耳咖啡禮盒。

## 接真的 LLM（卡片大賽用，社團會寄 Gemini API key）

macOS / Linux：

```bash
export GOOGLE_API_KEY=...
MODEL="google_genai:gemini-3.5-flash-lite" uv run --with "langchain[google-genai]" xmas_squad.py
```

Windows PowerShell：

```powershell
$env:GOOGLE_API_KEY="..."; $env:MODEL="google_genai:gemini-3.5-flash-lite"
uv run --with "langchain[google-genai]" xmas_squad.py
```

方式 B（pip）：先 `pip install "langchain[google-genai]"`，再設定同樣的環境變數後 `python xmas_squad.py`。

方式 C（Colab）：把 key 存進左側鑰匙圖示「Secrets」（名稱 `GOOGLE_API_KEY`），再照筆記本第 6 格操作。key 不要直接貼進程式碼。

自己有 OpenAI / Anthropic key 也可以：`MODEL` 換成 `openai:<模型名>` 或 `anthropic:<模型名>`，套件換成 `langchain[openai]` / `langchain[anthropic]`，環境變數換成 `OPENAI_API_KEY` / `ANTHROPIC_API_KEY`。LLM 呼叫失敗（網路、rate limit）時，那一步會自動改用模擬結果，不會中斷。

## 分級練習

每一關的參考解答在 [`../solutions/`](../solutions/README.md)，建議先自己做，卡住或做完再對答案。

| 等級 | 練習 | 要改哪裡 |
| --- | --- | --- |
| Lv1 新手 | 換成你自己的交換對象與預算；在 `GIFT_SHOP` 加 2 個禮物 | 檔案最上方「新手可以改這裡」 |
| Lv1 新手 | 把預算改成 100，觀察麋鹿退件到上限後停下來 | `BUDGET` |
| Lv2 入門 | 在 `ELVES` 加一個「聖誕精靈」（style 用「聖誕」），並在倉庫加帶「聖誕」標籤的禮物 | `ELVES`、`GIFT_SHOP` |
| Lv2 入門 | 在 `WISHES` 加你自己的祝福語 | `WISHES` |
| Lv3 中階 | 接真實 LLM，比較模擬模式與 LLM 模式挑的禮物和卡片 | 環境變數 `MODEL` |
| Lv3 中階 | 讓麋鹿多一條規則：卡片必須提到至少一個興趣關鍵字 | `reindeer()` |
| Lv4 進階 | 混合式審核：規則檢查預算，再用 LLM 檢查卡片語氣 | `reindeer()` |
| Lv4 進階 | Human-in-the-loop：送出前用 `interrupt()` 讓你同意或退件（需加 checkpointer） | `build()` |
| Lv4 進階 | 真正的 Supervisor：讓聖誕老人用 structured output 決定要叫哪些精靈 | `dispatch_elves()` |
| Lv5 挑戰 | 全社團 Secret Santa：輸入名單，先隨機配對（不能抽到自己），再對每一組平行跑整個小隊 | 新增外層 graph |
| Lv5 挑戰 | 研究生版 Paper Squad：把禮物倉庫換成 arXiv，完成 `squad_starter.py` 的 3 個 TODO | `paper_squad/` |
