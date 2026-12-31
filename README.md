# 站外還原模型 DEMO 版

[English](README.en.md)

估計臉書、Google、YouTube、TikTok 這些站外廣告，實際在 Amazon 賣了幾件。把檔案丟進 Claude 就能跑。

這個 DEMO 是簡化版，只會這一件事。在同一份模擬考卷上，準度比完整版低。完整版沒有公開。兩個版本都只用模擬的店考過，還沒有真實帳戶的驗證。

## 它算的是「點了站外廣告，14 天內在 Amazon 買了幾件」

- **有算**：站外廣告被點之後 14 天內，在 Amazon 買的件數。有投廣告的商品，加上一起帶動的同品牌其他商品，都算進去。指標的算法跟 Amazon 站內廣告報表一致，歸因窗口統一用 14 天。有給售價的話，會順便換算 ROAS（廣告帶來的銷售額 ÷ 廣告花費）。
- **沒算**：本來就會買的人沒有扣掉，所以這個數字不等於廣告「多帶來」的銷售。
- **只給市場合計**：每個市場一列，不給每個活動的數字。

## 算法：用兩種方式各估一次，取中間

同一個市場裡，同一類廣告、同一種落地方式的活動合成一組，每一組算兩個估計：

1. **從 Amazon 記到的件數估**：Amazon Attribution 記到的件數 × 2。這個 2 是取整數的粗略倍數。
2. **從點擊估**：點到 Amazon 的次數 × 行情 ÷ 100。

行情的意思是「每 100 次點到 Amazon，大約賣幾件」，放在 `rates_demo.csv`：

| 廣告類別 | 廣告直接連到 Amazon | 先到自己官網，再按按鈕去 Amazon |
|---|---|---|
| 搜尋廣告（search） | 3.61 | 6.49 |
| 社群廣告（social） | 2.70 | 4.86 |
| 影片廣告、展示型廣告（video_display） | 1.48 | 2.66 |

兩個估計取幾何平均（相乘再開根號），而且不會低於 Amazon 已經記到的件數。Amazon 記到 0 件，或沒有 Amazon Attribution 的資料時，只用第 2 種。最後加總到市場。

例子：搜尋廣告直接連到 Amazon，點了 1,000 次，Amazon 記到 12 件。第 1 種估 24 件，第 2 種估 36.1 件，DEMO 估計賣 29.4 件。

## 三步就能用

1. **下載**：在這個頁面按綠色的「Code」，選「Download ZIP」，解壓縮。
2. **丟進 Claude**：開一個新對話（要開啟 Claude 的程式執行功能），把解壓縮後的 `demo.py`、`rates_demo.csv`、`README.md` 三個檔，和你自己的站外廣告報表、Amazon Attribution 報表一起上傳。廣告報表要有每天、每個活動的點擊和花費；Amazon Attribution 報表要有每個活動的「已售出的單位總數」，期間跟廣告報表一樣。
3. **把下面這段話貼給 Claude**：

```
我上傳了「站外還原模型 DEMO 版」的檔案，還有我的站外廣告報表和 Amazon Attribution 報表。請幫我：
1. 先讀 README.md。
2. 把我的報表整理成 campaigns.csv、daily.csv 和 attribution.csv（欄位照 README），放進一個新資料夾。
   - category（廣告類別）：Google 搜尋廣告（品牌字、一般字都算）填 search；臉書、TikTok 這類社群動態裡的廣告填 social；YouTube 這類影片廣告、展示型廣告填 video_display。
   - landing（落地方式）：廣告直接連到 Amazon 填 direct；先到我自己的官網，再按按鈕去 Amazon 填 via_site。
   - amazon_clicks（點到 Amazon 的次數）：direct 的活動填廣告點擊數；via_site 的活動填官網上「前往 Amazon」按鈕被點的次數。
   - attributed_units（Amazon 記到的件數）：填 Amazon Attribution 報表的「已售出的單位總數」（Total units sold），不要拿「已售出的單位」（Units sold）。活動名稱跟 campaigns.csv 對起來，對不上的列出來問我。沒有這份報表的市場就不要填，不要補 0。
3. 我會告訴你每個市場的每件平均售價，請做成 prices.csv（沒給就跳過）。
4. 執行 python3 demo.py 新資料夾，把結果給我看，用白話說明每個數字的意思。
```

想先看看長什麼樣子，可以跑範例店（模擬的）：`python3 demo.py sample`（結果在 `sample/result.csv`）。

## 要準備的三張表（第四張選填）

| 檔名 | 欄位 | 說明 |
|---|---|---|
| `campaigns.csv` | campaign, market, category, landing | 每個活動一列：活動名稱、市場（US、JP、DE…）、廣告類別、落地方式 |
| `daily.csv` | date, campaign, clicks, spend, amazon_clicks | 每天每個活動一列：日期、活動名稱、點擊、花費、點到 Amazon 的次數 |
| `attribution.csv` | campaign, attributed_units | 每個活動一列：活動名稱（跟 `campaigns.csv` 一樣）、Amazon Attribution 記到的件數。期間跟 `daily.csv` 一樣 |
| `prices.csv`（選填） | market, avg_price | 每個市場一列：每件平均售價。有給才會算銷售額、ROAS、ACOS |

`attributed_units` 要拿 Amazon Attribution（後台中文叫「亞馬遜引流洞察」）報表的「已售出的單位總數」（Total units sold），它包含有投廣告的商品和同品牌其他商品。旁邊的「已售出的單位」（Units sold）只算有投廣告的商品，不要拿錯（[Amazon 官方說明](https://advertising.amazon.com/library/guides/basics-of-amazon-attribution)）。Amazon Attribution 免費，賣家要有品牌註冊才能用。目前只有部分站點有，以[Amazon 官方說明](https://advertising.amazon.com/library/guides/basics-of-amazon-attribution)為準；沒有的站照樣能跑，只能參考。

沒有 `attribution.csv` 也跑得動，這時候只用點擊和行情估，準度明顯較差，只能參考。只有某個市場沒有資料的話，那個市場不要填就好。

花費和售價要用同一種幣別。只需要 Python 的 pandas。

結果會印在畫面上，也會寫成 `result.csv`：市場、點擊、點到 Amazon 的次數、花費、CPC（每次點擊的花費）、Amazon 記到的件數、估計件數、差幾倍；有給售價時再加估計銷售額、ROAS、ACOS（廣告花費 ÷ 銷售額）。範例店跑出來是這樣：

| 市場 | Amazon 記到 | 還原後估計 | 差幾倍 |
|---|---|---|---|
| AU | 沒有，改用點擊和行情估 | 273.1 件 | – |
| US | 307 件 | 809.7 件 | 2.64 倍 |

US 有 Amazon Attribution 的資料，兩種方式都用上。AU 示範沒有 Amazon Attribution 資料的市場：改用點擊和行情估，一樣算得出來，會附提醒。

遇到下面三種情況，那個市場會附一句提醒：

- **可能偏低**：Amazon 記到的件數高於用點擊推算的。看到這句，請先確認期間和欄位沒拿錯。
- **沒有 Amazon Attribution 的資料**：準度明顯較差，只能參考。
- **Amazon 記到不到 100 件**：件數少，誤差較大。

有活動沒對上 Amazon Attribution 的件數，或整個市場記到 0 件，也會在畫面和 `result.csv` 裡寫出來。

## 同一份模擬考卷，DEMO 10 題對 5 題，完整版對 7 到 8 題

考卷是 1,500 間模擬的店，共 3,480 題。一題就是一間店的一個市場，每一題都有標準答案。跟正確答案差 25% 以內算對，例如正確答案是 100 件，估 75 到 125 件就算對。

| 做法 | 10 題對幾題 |
|---|---|
| 直接照 Amazon 給的數字（Amazon Attribution） | 2 題 |
| 這個 DEMO | 5 題 |
| 完整版（沒有公開） | 7 到 8 題 |
| 完整版標「很有把握」的題目，大約每 6 題有 1 題 | 9 題以上 |

- DEMO 沒答對的題目，多算和少算大約六比四。少算的通常少四成左右，多算的通常多四成八左右。
- 模擬的店裡，Amazon 漏記多少是出題時設定的。真實世界漏記多少，我在公開資料裡查不到。

所以 DEMO 適合拿來理解這套方法、抓大概的量級，不適合直接拿來做預算決定。

## 各版本前後加起來，考過 3 萬 6 千多題模擬題

這是從早期版本到現在的累計題數，包含估站內廣告那部分的考題，不是同一個版本考完全部。

## 完整版沒有公開，它還做得到這三件事

- 估站內廣告的單，有幾成不打廣告也會賣。
- 站外跟站內用一致的指標、同樣 14 天的窗口，比哪邊划算。
- 標出站外的數字哪些可以信。

## 目前只在模擬資料上驗證過

上面的成績和功能，都只用模擬的店考過，還沒有用真實帳戶驗證。真實帳戶上的準度目前還不知道。

## 想分析站外以外的東西，可以用分析套件

營收為什麼變了、站內廣告、Buy Box、庫存、接下來 13 週，這些在另一個程式庫：[Amazon 數據分析套件](https://github.com/kevin-amzdata/amazon-analysis-kit)。它的站外部分用的就是這個 DEMO 版。

## 作者

Kevin Cheng

- Threads：[@kevin.amzdata](https://www.threads.com/@kevin.amzdata)
- LinkedIn：[kevin-amzdata](https://www.linkedin.com/in/kevin-amzdata)
- X：[@kevin_amzdata](https://x.com/kevin_amzdata)

## 授權：可以用、可以改、可以商用，要標名

本專案採用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。使用或改寫時請標明出處：Kevin Cheng，並說明你改了什麼。全文見 [LICENSE](LICENSE)。

Copyright (c) 2026 Kevin Cheng
