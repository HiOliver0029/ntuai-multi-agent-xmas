# 闖關詳解

12/7 Multi-Agent 聖誕社課的 Lv1–Lv5 參考解答，還有理論小補帖實驗與點子菜單的答案。建議先自己做一次，卡住或做完再來對答案。參考解不是唯一解，跑得出過關條件就算過關。

## 怎麼執行

詳解只寫出「要改的地方」：每個檔案先載入主程式 `xmas_squad/xmas_squad.py`，再把要改的設定或函式換掉。你在自己的 `xmas_squad.py` 裡直接改，效果完全一樣。

```bash
cd solutions
uv run lv1.py                      # 模擬模式，不需 API key
uv run lv4b_human_in_the_loop.py   # 會停下來問你要不要送出
```

需要 LLM 的題目（Lv3 比較、Lv4-A）：

```bash
export GOOGLE_API_KEY=...
MODEL="google_genai:gemini-3.5-flash-lite" uv run --with "langchain[google-genai]" lv4a_hybrid_review.py
```

用 pip 的話，把 `uv run` 換成 `python`。

**用 Colab 的同學**：在第 3 格（程式本體）下面新增一格，把詳解裡的函式貼進去，拿掉 `base.` 前綴，也不用貼 `base.reindeer = reindeer` 這種行，然後重跑第 4 格。因為 `build()` 每次都會拿最新定義的函式，所以新貼的版本會直接生效。只改設定的題目（Lv1、Lv2），直接改第 2 格就好。

| 檔案 | 關卡 |
| --- | --- |
| `lv1.py` | Lv1：換對象、加禮物、預算改成 100 |
| `lv2.py` | Lv2：新增聖誕精靈、加禮物、加祝福語 |
| `lv3_keyword_rule.py` | Lv3：麋鹿新規則（卡片要提到關鍵字） |
| `lv3_compare.py` | Lv3：比較模擬模式和 LLM 模式 |
| `lv4a_hybrid_review.py` | Lv4-A：規則加 LLM 的混合審核 |
| `lv4b_human_in_the_loop.py` | Lv4-B：用 `interrupt()` 讓你親自批准 |
| `lv4c_supervisor.py` | Lv4-C：Supervisor 動態派工 |
| `lv5_secret_santa.py` | Lv5：全社團 Secret Santa 配對 |
| `../paper_squad/squad.py` | Lv5：Paper Squad 解答版（說明見最後一節） |
| `extra_ideas.py` | 點子菜單「會一點 Python」的三題 |

---

## Lv1：換成你的交換對象、加 2 個禮物

```python
RECEIVER = "系上學妹，喜歡貓和爬山，最近壓力很大"
GIFT_SHOP = [
    ...,
    {"name": "貓咪造型便利貼", "price": 80, "tags": ["貓", "有梗"]},
    {"name": "登山保溫瓶", "price": 480, "tags": ["爬山", "實用"]},
]
```

**你應該看到**：聖誕老人抓到關鍵字「爬山、貓」，禮物倉庫的候選清單出現你的新禮物。聖誕老人先挑 890 元的靠墊被退件，再改送預算內的登山保溫瓶。

**為什麼**：聖誕老人的關鍵字只會從「倉庫裡出現過的標籤」挑。你加了 `"爬山"` 這個標籤，它才會變成可以被抓到的關鍵字。

**常見錯誤**

- 新禮物的 tags 跟對方的描述沒有交集，它就不會出現在候選清單。
- list 裡每一項後面忘了逗號，或字串少了引號，會出現 `SyntaxError`。

## Lv1：預算改成 100

**你應該看到**：聖誕老人兩次都挑 890 元的靠墊，麋鹿兩次都退件，最後印出「麋鹿還有意見：超出預算 790 元」。

**為什麼**

- 3 隻精靈的提案都超過 100 元，聖誕老人找不到預算內的可以換，只好挑原本那個。
- 挑滿 `MAX_PICKS`（2 次）後，`after_review` 讓流程直接結束，不會無限重挑。這就是理論講的「迴圈一定要有上限」。

**延伸觀察**：就算倉庫有 80 元的貓咪便利貼，也沒有精靈提它。因為精靈的工作單 `ElfTask` 裡沒有預算，它們只看自己的風格。要修好，可以把 `budget` 也放進工作單，這是個好練習。

## Lv2：新增一隻精靈

```python
ELVES = [
    ...,
    {"name": "聖誕精靈", "style": "聖誕", "persona": "只挑最有聖誕氣氛的東西"},
]
GIFT_SHOP = [
    ...,
    {"name": "麋鹿造型咖啡濾杯", "price": 320, "tags": ["聖誕", "咖啡"]},
    {"name": "聖誕限定貓咪襪", "price": 180, "tags": ["聖誕", "貓"]},
]
WISHES = {..., "聖誕": "每天都像聖誕節一樣開心"}
```

**你應該看到**：終端機多一行 `[聖誕精靈] 我提案「麋鹿造型咖啡濾杯」`。最後送什麼不一定會變，因為聖誕老人還是從所有提案裡挑。

**常見錯誤**

- 禮物只寫 `["聖誕"]` 一個標籤：禮物倉庫是用對方的興趣查表，所以它不會進候選清單，聖誕精靈會說「倉庫沒有『聖誕』的，先挑最相關的」。標籤要同時有「聖誕」和一個對方的興趣。
- 加了祝福語卻沒出現：`WISHES` 只會用到出現在對方描述裡的關鍵字，而且最多用 2 句。`lv2.py` 第二次執行的對象寫了「最愛聖誕節」，卡片才會用到新的祝福語。

**觀念**：多一隻精靈只要多一行設定。這就是 `Send` 平行派工的好處：派工的程式不用改。

## Lv3：麋鹿新規則

```python
def reindeer(s):
    c = s["choice"]
    if c["price"] > s["budget"]:
        fb = f"超出預算 {c['price'] - s['budget']} 元，請換一個"
    elif len(s["card"]) > 80:
        fb = "卡片太長了，請縮短到 80 字以內"
    elif s["keywords"] and not any(k in s["card"] for k in s["keywords"]):
        fb = f"卡片沒提到對方的興趣（{'、'.join(s['keywords'])}），請加進去"
    else:
        fb = ""
    ...
```

**你應該看到**

- 預設對象會通過，因為卡片寫了「咖啡永遠喝不完」。
- 改成「最近壓力很大，需要療癒」就會被退件：關鍵字只有「療癒」，可是 `WISHES` 沒有療癒的祝福，卡片變成「新的一年一切順利」。

**為什麼要先檢查 `s["keywords"]`**：描述裡如果一個標籤都沒有，`keywords` 是空的，`any(...)` 永遠是 False，就會永遠退件。

**觀念**：模擬模式的卡片是固定句型，重挑也寫不出新的，所以會退件到上限。LLM 模式下，聖誕老人會在 prompt 裡讀到「卡片沒提到療癒」，下一張就會改好。這就是「回饋要具體」的意思。

## Lv3：比較模擬模式和 LLM 模式

`lv3_compare.py` 故意用「每天靠拿鐵續命、養了兩隻喵星人的室友」。

| | 模擬模式 | LLM 模式 |
| --- | --- | --- |
| 關鍵字 | 找不到（描述裡沒有「咖啡」「貓」這兩個字） | 咖啡、貓 |
| 候選清單 | 全部 10 個 | 只剩相關的 |
| 卡片 | 「新的一年一切順利」 | 會提到拿鐵或貓 |

**觀念**：模擬模式用字串比對，LLM 看得懂同義詞。也因為這樣，LLM 可能挑出不在倉庫裡的禮物，所以程式在 `elf()` 裡用 `price_of()` 檢查，編出來的禮物一律不收。

## Lv4-A：混合式審核

做法是先跑原本的規則麋鹿，通過了才請 LLM 評語氣。LLM 的回答用 `ToneCheck`（`ok` + `reason`）規定格式。完整程式見 `lv4a_hybrid_review.py`。

**設計重點**

1. **規則在前**：預算、字數用程式檢查，確定又免費，LLM 只處理規則寫不出來的部分。
2. **評分標準寫清楚**：prompt 裡列出語氣溫暖、和興趣有關、不冒犯三項，而不是只問「這張卡片好不好」。
3. **LLM 失敗不能卡住流程**：`ask()` 回傳 `None` 時就略過語氣檢查，模擬模式也一樣。

**你應該看到（LLM 模式）**：多一行「語氣檢查也通過！」，或「語氣退件：…」之後聖誕老人改寫卡片。

## Lv4-B：Human-in-the-loop

做法是在麋鹿後面加一個 `human` 節點，裡面呼叫 `interrupt()`，流程會停在這裡。外面讀到問題後，用 `Command(resume=答案)` 讓它接著跑。完整程式見 `lv4b_human_in_the_loop.py`。

```python
def human(s):
    answer = interrupt({"gift": ..., "card": ...})   # 停在這裡，等你回答
    if answer == "y":
        return {"feedback": ""}
    return {"feedback": f"主人退件：{answer}", "banned": [s["choice"]["gift"]]}

app = g.compile(checkpointer=InMemorySaver())        # 一定要有 checkpointer
config = {"configurable": {"thread_id": "santa-1"}}
app.invoke(輸入, config)
while app.get_state(config).next:                    # 還停在 human
    app.invoke(Command(resume=input("y 或退件原因：")), config)
```

**你應該看到**：輸入「不要咖啡」後，聖誕老人改挑 GPU 不要當機馬克杯，再問你一次，輸入 y 才送出。

**常見錯誤**

- **沒加 checkpointer**：流程暫停後沒地方存 state，就無法接著跑，LangGraph 會直接報錯。
- **每次用不同的 thread_id**：等於開新存檔，找不到剛剛停下的地方。
- **在 `interrupt()` 前面做有副作用的事（例如寄信）**：恢復執行時，整個節點會從頭再跑一次，那件事會做兩次。

**為什麼要 `banned`**：模擬模式的聖誕老人看不懂「不要咖啡」，所以把退件過的禮物記下來，下次直接排除。LLM 模式下，聖誕老人也會讀到你的退件原因。

## Lv4-C：Supervisor 動態派工

做法是在禮物倉庫後面加一個 `santa_assign` 節點。LLM 用 structured output（`Team`）回傳這次要派哪些精靈，`dispatch_elves` 只派名單上的。完整程式見 `lv4c_supervisor.py`。

**你應該看到**：模擬模式會派「實用精靈、搞笑精靈」兩隻，因為預算內的候選禮物這兩種風格最多。只有兩個提案而且都在預算內，所以第一次就審核通過，連 LLM 呼叫都少了。

**設計重點**

- LLM 回傳的名字要跟 `ELVES` 比對，不在名單上的直接丟掉（`n in names`），不能相信 LLM 不會亂編。
- 這就是 workflow 和 agent 的差別：原本由程式決定派誰，現在交給 LLM 決定。代價是行為比較難預測。

## Lv5：全社團 Secret Santa

做法是外層再包一張 graph：抽籤 → 每一組用 `Send` 平行跑整個聖誕小隊 → 彙整成一張表。原本的小隊（`base.build()`）在這裡被當成一個節點使用，也就是 subgraph。完整程式見 `lv5_secret_santa.py`。

**抽籤不能抽到自己**：一直洗牌，直到沒有人抽到自己為止。這種排列叫 derangement，2 人以上一定洗得到。

```python
while True:
    targets = names[:]
    rng.shuffle(targets)
    if all(a != b for a, b in zip(names, targets)):
        break
```

**設計重點**

- 外層結果用 `Annotated[list, operator.add]` 合併，跟精靈提案的寫法一樣。
- 5 組同時跑，每個角色的發言會混在一起，所以 `QUIET = True` 先把內層的 `say()` 關掉。
- `SEED` 固定時，每次抽籤結果都一樣，方便除錯。改成 `None` 才是真的隨機。

---

## 理論小補帖的實驗答案

| 實驗 | 結果 | 說明 |
| --- | --- | --- |
| 3 隻精靈的 style 都改成「實用」 | 3 個提案都是掛耳咖啡禮盒 | 角色一樣，多個 agent 就只是重複花錢，多樣性消失 |
| 加一隻風格完全不同的精靈 | 多一個提案；最後的選擇不一定變 | 選擇權在聖誕老人，精靈只負責提案 |
| `MAX_PICKS` 改成 1 | 送出 890 元的靠墊，最後印出「麋鹿還有意見：超出預算 390 元」 | 沒有重挑機會，審核只能抱怨、擋不住。上限太小，審核就失去作用 |

## 點子菜單參考解

**不寫程式，只改設定**：答案見上一節，以及上面的 Lv3 比較。

**會一點 Python**（`extra_ideas.py`）

1. **禁用詞**：先跑原本的規則，通過了再檢查 `any(w in s["card"] for w in BANNED_WORDS)`。
2. **for 迴圈幫 3 個人挑**：`app = build()` 只做一次，迴圈裡重複 `app.invoke(...)`。
3. **提案比較表**：包一層 `santa_pick`，在第一次挑之前把 `s["proposals"]` 依價格排序印出。你會發現「老是熬夜的室友、預算 300」那一組，三個提案全部超支，這也是 Lv1 延伸觀察提到的問題。

**熟 LangGraph**：就是上面的 Lv4-B、Lv4-C、Lv5。

## Paper Squad 3 個 TODO

解答在 `paper_squad/squad.py`，下面是三個 TODO 的參考答案。

**TODO 1：reader 讀一篇摘要**

```python
p = s["paper"]
note = llm(Note).invoke(
    f"研究問題：{s['question']}\n"
    f"只根據下面這篇摘要做筆記，不要補充摘要以外的知識。\n"
    f"標題：{p['title']}\n摘要：{p['abstract']}"
)
return {"notes": [{"paper_id": p["id"], "title": p["title"], **note.model_dump()}]}
```

重點有兩個：

- `paper_id` 由程式填，不讓 LLM 抄寫，避免引用錯論文。
- prompt 要求「只根據摘要」，降低幻覺。

**TODO 2：平行派工**

```python
return [Send("reader", {"question": s["question"], "paper": p}) for p in s["papers"]]
```

跟 `dispatch_elves` 一模一樣：一篇論文一個 `Send`。

**TODO 3：critic 之後的條件邊**

```python
if not s["feedback"] or s["rounds"] >= MAX_ROUNDS:
    return END
return "writer"
```

跟 `after_review` 一模一樣：通過、或改滿次數就結束。

做完會發現，Paper Squad 和聖誕小隊是同一個骨架：

| 聖誕小隊 | Paper Squad |
| --- | --- |
| 禮物倉庫 | arXiv 搜尋 |
| 精靈 | reader |
| 聖誕老人寫卡片 | writer |
| 麋鹿 | critic |
