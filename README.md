# 聖誕老人也在用 Multi-Agent：打造你的交換禮物小隊

NTUAI 技術社課・聖誕特別場｜2026/12/7（一）19:00–21:00｜新生教學館 505

用 LangGraph 組一支「聖誕交換禮物小隊」：聖誕老人拆需求、禮物倉庫查表、3 隻精靈同時提案、麋鹿魯道夫審核預算，最後寫出一張聖誕卡片。不用 API key 就能跑（模擬模式），會一點 Python 就能完成。

[![在 Colab 開啟](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/HiOliver0029/ntuai-multi-agent-xmas/blob/main/xmas_squad/xmas_squad_colab.ipynb)

## 下載

- 不會用 git：按右上角綠色 **Code → Download ZIP**，或直接下載 [main.zip](https://github.com/HiOliver0029/ntuai-multi-agent-xmas/archive/refs/heads/main.zip)，解壓縮即可。
- 會用 git：`git clone https://github.com/HiOliver0029/ntuai-multi-agent-xmas.git`
- 不想裝任何東西：點上面的「Open in Colab」按鈕。

## 課前準備（12/6 前，約 15 分鐘）

三種方式擇一，看到聖誕卡片就算準備好了。完整步驟與常見問題見 [docs/課前準備清單.md](docs/課前準備清單.md)。

| 方式 | 適合 | 指令 |
| --- | --- | --- |
| A. uv（推薦） | 上過 Module 2/3、已裝 uv | `cd xmas_squad` → `uv run xmas_squad.py` |
| B. pip | 電腦已有 Python 3.10 以上 | `pip install -r requirements.txt` → `python xmas_squad/xmas_squad.py` |
| C. Colab | 不想在電腦裝任何東西 | 點上面的「Open in Colab」，由上而下按 ▶ |

成功的話最後會看到：

```text
********************************************
  禮物：掛耳咖啡禮盒（380 元，實用精靈提案）
  卡片：聖誕快樂！送你「掛耳咖啡禮盒」，祝你咖啡永遠喝不完、實驗一次就跑出來！
  —— 你的神秘聖誕老人
********************************************
```

把這個框框截圖貼到 Discord `#xmas-squad` 報到。

## 檔案

| 路徑 | 內容 |
| --- | --- |
| `xmas_squad/xmas_squad.py` | 主線範例，不用改就能跑；檔案最上方是「新手可以改這裡」 |
| `xmas_squad/xmas_squad_colab.ipynb` | 同一份程式的 Colab 版 |
| `xmas_squad/README.md` | 接真實 LLM 的方法與 Lv1–Lv5 闖關表 |
| `paper_squad/` | Lv5 研究生挑戰：論文速讀小隊（`squad_starter.py` 有 3 個 TODO，`squad.py` 是解答） |
| `docs/課前準備清單.md` | 安裝步驟與常見問題 |
| `solutions/` | Lv1–Lv5 闖關詳解：每關一支可執行的參考解，說明在 `solutions/README.md`；Colab 版是 `solutions_colab.ipynb` |

## 闖關詳解

做完一關就可以對答案：[`solutions/README.md`](solutions/README.md) 有每一關的答案、原理、應該看到的結果與常見錯誤。建議先自己試，卡住超過 5 分鐘再看。

- 本機：`cd solutions` → `uv run lv1.py`（其他關卡把檔名換掉）
- Colab：[打開 solutions_colab.ipynb](https://colab.research.google.com/github/HiOliver0029/ntuai-multi-agent-xmas/blob/main/solutions/solutions_colab.ipynb)，由上而下按 ▶

## 架構

```text
聖誕老人（拆需求）→ 禮物倉庫（工具，不用 LLM）→ 精靈 ×3（平行提案）
      → 聖誕老人（挑禮物、寫卡片）⇄ 麋鹿魯道夫（審核預算，最多重挑 2 次）→ 禮物 + 卡片
```

用到的協作模式：Orchestrator–workers（聖誕老人）、平行 fan-out（精靈，LangGraph `Send`）、Evaluator–optimizer（麋鹿）。

## API key

只有課堂最後的聖誕卡片大賽需要接真的 LLM。有在報名表申請的同學，社團會在 12/5 前用 email 個別寄送 key。**key 只放在環境變數或 Colab Secrets，不要寫進程式碼、不要 commit 到 GitHub。** LLM 呼叫失敗時程式會自動改用模擬結果，不會中斷。

## 延伸閱讀

- Anthropic, [Building effective agents](https://www.anthropic.com/research/building-effective-agents)（2024）
- Anthropic, [How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)（2025）
- Cognition, [Don't Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents)（2025）
- Cemri et al., [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657)（MAST, 2025）
