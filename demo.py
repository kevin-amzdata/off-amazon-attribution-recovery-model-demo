"""Off-Amazon Attribution Recovery Model - DEMO / 站外還原模型 DEMO 版

用法 Usage:
    python3 demo.py 資料夾
    python3 demo.py my_folder

資料夾裡要有 / The folder needs:
    campaigns.csv    campaign, market, category, landing
    daily.csv        date, campaign, clicks, spend, amazon_clicks
    attribution.csv  campaign, attributed_units  (沒有也能跑，但只能參考 / runs without it, rough reference only)
    prices.csv       market, avg_price           (選填 optional)

算法 / What it does:
    同一個市場、同一類廣告、同一種落地方式，合成一組，每組算兩個估計：
      1. Amazon Attribution 記到的件數 x 2
      2. 點到 Amazon 的次數 x rates_demo.csv 的行情 / 100
    取兩個的幾何平均（相乘再開根號），而且不低於 Amazon 已經記到的件數。
    Amazon 沒記到、或沒有 Amazon Attribution 的資料時，只用第 2 個。最後加總到市場。
    Campaigns with the same market, ad category and landing form one group.
    Each group gets two estimates: (1) units recorded by Amazon Attribution x 2,
    (2) amazon_clicks x benchmark / 100. The result is their geometric mean, never
    below the units Amazon already recorded. With no recorded units, only (2) is used.
    Groups are then added up by market.

Copyright (c) 2026 Kevin Cheng. CC BY 4.0.
"""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH_FILE = os.path.join(HERE, "rates_demo.csv")

CATEGORIES = ["search", "social", "video_display"]
LANDINGS = ["direct", "via_site"]

NEED = {
    "campaigns.csv": ["campaign", "market", "category", "landing"],
    "daily.csv": ["date", "campaign", "clicks", "spend", "amazon_clicks"],
    "attribution.csv": ["campaign", "attributed_units"],
    "prices.csv": ["market", "avg_price"],
}

GROUP = ["market", "category", "landing"]

# 每個市場最多附一句提醒 / at most one reminder per market
REMIND = {
    "no_data": ("這個市場沒有 Amazon Attribution 的資料，準度明顯較差，只能參考。",
                "No Amazon Attribution data for this market. Clearly less accurate; rough reference only."),
    "low": ("可能偏低。Amazon 記到的件數高於用點擊推算的。請先確認期間和欄位沒拿錯。",
            "May be too low. Amazon recorded more units than the clicks suggest. "
            "First check that the dates and the column are right."),
    "small": ("Amazon 記到不到 100 件，件數少，誤差較大。",
              "Amazon recorded fewer than 100 units. Small numbers, larger error."),
    "": ("", ""),
}


class InputProblem(Exception):
    """資料有問題時用這個，訊息直接給人看。"""


def _read(folder, name, required=True):
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        if required:
            raise InputProblem(
                f"找不到 {name}。請確認資料夾裡有這個檔，檔名要一模一樣（全小寫）。\n"
                f"Missing file: {name}"
            )
        return None
    try:
        df = pd.read_csv(path, encoding="utf-8-sig")
    except Exception as e:  # 檔案壞掉、不是 csv
        raise InputProblem(f"{name} 打不開，請確認它是 csv 檔。\nCannot read {name}: {e}")
    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = [c for c in NEED[name] if c not in df.columns]
    if missing:
        raise InputProblem(
            f"{name} 少了這些欄位：{', '.join(missing)}\n"
            f"這個檔需要的欄位是：{', '.join(NEED[name])}\n"
            f"{name} is missing column(s): {', '.join(missing)}"
        )
    if len(df) == 0:
        raise InputProblem(f"{name} 是空的，裡面沒有任何資料列。\n{name} has no rows.")
    return df


def _numbers(df, cols, name, allow_blank=()):
    for c in cols:
        raw = df[c]
        val = pd.to_numeric(raw.astype(str).str.replace(",", "", regex=False).str.strip()
                            .replace({"": None, "nan": None}), errors="coerce")
        bad = val.isna() & raw.notna() & (raw.astype(str).str.strip() != "")
        if bad.any():
            i = bad[bad].index[0]
            raise InputProblem(
                f"{name} 的 {c} 欄第 {i + 2} 列不是數字：「{raw[i]}」。請只填數字。\n"
                f"{name}, column {c}, row {i + 2} is not a number."
            )
        if c not in allow_blank and val.isna().any():
            i = val[val.isna()].index[0]
            raise InputProblem(
                f"{name} 的 {c} 欄第 {i + 2} 列是空的。沒有的話請填 0。\n"
                f"{name}, column {c}, row {i + 2} is blank."
            )
        if (val < 0).any():
            i = val[val < 0].index[0]
            raise InputProblem(
                f"{name} 的 {c} 欄第 {i + 2} 列是負數，這裡不能是負數。\n"
                f"{name}, column {c}, row {i + 2} is negative."
            )
        df[c] = val
    return df


def _clean_text(s):
    return s.astype(str).str.strip()


def _stop_if_more_units_than_clicks(daily, camps, attribution):
    """同一組裡，Amazon 記到的件數比點到 Amazon 的次數還多，通常是欄位或期間拿錯。"""
    clicks = daily.groupby(GROUP)["amazon_clicks"].sum()
    units = attribution.merge(camps, on="campaign").groupby(GROUP)["attributed_units"].sum()
    clicks = clicks.reindex(units.index, fill_value=0)
    bad = units[units > clicks]
    if len(bad):
        k = bad.index[0]
        names = camps.loc[(camps[GROUP] == list(k)).all(axis=1), "campaign"]
        raise InputProblem(
            f"{k[0]} 市場這幾個活動（{k[1]}、{k[2]}）：{', '.join(names[:5])}\n"
            f"合起來 Amazon 記到 {bad.iloc[0]:,.0f} 件，比點到 Amazon 的 {clicks[k]:,.0f} 次還多，很可能有資料拿錯了。請檢查：\n"
            f"  1. attributed_units 要拿「已售出的單位總數」（Total units sold），不是點擊或金額。\n"
            f"  2. attribution.csv 和 daily.csv 的期間要一樣。\n"
            f"  3. 這幾個活動在 daily.csv 裡有沒有漏掉。\n"
            f"{k[0]} / {k[1]} / {k[2]}: Amazon recorded {bad.iloc[0]:,.0f} units but only {clicks[k]:,.0f} clicks reached Amazon.\n"
            f"Check that attributed_units is \"Total units sold\", that both files cover the same dates, "
            f"and that no campaign is missing from daily.csv."
        )


def read_inputs(folder):
    if not os.path.isdir(folder):
        raise InputProblem(f"找不到資料夾：{folder}\nFolder not found: {folder}")

    camps = _read(folder, "campaigns.csv")
    daily = _read(folder, "daily.csv")
    attribution = _read(folder, "attribution.csv", required=False)
    prices = _read(folder, "prices.csv", required=False)

    # campaigns.csv
    for c, zh in (("campaign", "活動名稱"), ("market", "市場")):
        blank = camps[c].isna() | (camps[c].astype(str).str.strip() == "")
        if blank.any():
            i = blank[blank].index[0]
            raise InputProblem(
                f"campaigns.csv 的 {c} 欄（{zh}）第 {i + 2} 列是空的，請補上。（填 NA 也會被當成空白）\n"
                f"campaigns.csv, column {c}, row {i + 2} is blank. (NA is read as blank too.)"
            )
    camps["campaign"] = _clean_text(camps["campaign"])
    camps["market"] = _clean_text(camps["market"]).str.upper()
    camps["category"] = _clean_text(camps["category"]).str.lower()
    camps["landing"] = _clean_text(camps["landing"]).str.lower()
    dup = camps["campaign"][camps["campaign"].duplicated()]
    if len(dup):
        raise InputProblem(
            f"campaigns.csv 裡有活動出現兩次以上：{', '.join(dup.unique()[:5])}\n"
            f"每個活動只能有一列。\nDuplicate campaign(s) in campaigns.csv."
        )
    bad = camps[~camps["category"].isin(CATEGORIES)]
    if len(bad):
        r = bad.iloc[0]
        raise InputProblem(
            f"campaigns.csv 的活動「{r['campaign']}」類別填成「{r['category']}」，這不是可以用的類別。\n"
            f"類別只能填這三種：search（搜尋廣告）、social（社群廣告）、video_display（影片廣告或展示型廣告）。\n"
            f"category must be one of: {', '.join(CATEGORIES)}"
        )
    bad = camps[~camps["landing"].isin(LANDINGS)]
    if len(bad):
        r = bad.iloc[0]
        raise InputProblem(
            f"campaigns.csv 的活動「{r['campaign']}」落地方式填成「{r['landing']}」，這不是可以用的值。\n"
            f"只能填：direct（廣告直接連到 Amazon）或 via_site（先到自己官網，再按按鈕去 Amazon）。\n"
            f"landing must be one of: {', '.join(LANDINGS)}"
        )

    # daily.csv
    daily["campaign"] = _clean_text(daily["campaign"])
    daily = _numbers(daily, ["clicks", "spend", "amazon_clicks"], "daily.csv", allow_blank=("amazon_clicks",))
    d = pd.to_datetime(daily["date"], errors="coerce")
    if d.isna().any():
        i = d[d.isna()].index[0]
        raise InputProblem(
            f"daily.csv 的 date 欄第 {i + 2} 列看不懂是哪一天：「{daily['date'][i]}」。請寫成 2026-01-31 這種格式。\n"
            f"daily.csv, row {i + 2}: date not readable (use YYYY-MM-DD)."
        )
    daily["date"] = d
    unknown = sorted(set(daily["campaign"]) - set(camps["campaign"]))
    if unknown:
        raise InputProblem(
            f"daily.csv 裡有活動不在 campaigns.csv 裡：{', '.join(unknown[:5])}\n"
            f"請在 campaigns.csv 補上這些活動的市場、類別、落地方式。\n"
            f"Campaign(s) in daily.csv not found in campaigns.csv."
        )
    daily = daily.merge(camps, on="campaign", how="left")
    blank = daily["amazon_clicks"].isna()
    if (blank & (daily["landing"] == "via_site")).any():
        r = daily[blank & (daily["landing"] == "via_site")].iloc[0]
        raise InputProblem(
            f"活動「{r['campaign']}」是先到官網再去 Amazon（via_site），但 daily.csv 的 amazon_clicks 是空的。\n"
            f"請填官網上「前往 Amazon」按鈕被點了幾次。\n"
            f"amazon_clicks is blank for a via_site campaign."
        )
    notes = []
    if blank.any():
        daily.loc[blank, "amazon_clicks"] = daily.loc[blank, "clicks"]
        notes.append(f"注意：有 {int(blank.sum())} 列直接連到 Amazon 的活動沒填 amazon_clicks，已改用 clicks。\n"
                     f"Note: {int(blank.sum())} row(s) of direct campaigns had no amazon_clicks, so clicks was used instead.")

    # attribution.csv（沒有也能跑）
    if attribution is None:
        notes.append("注意：沒有 attribution.csv，這次只用點擊和行情估，準度明顯較差，只能參考。\n"
                     "Note: no attribution.csv, so this run uses clicks and benchmarks only. Rough reference only.")
    else:
        a = attribution
        a["campaign"] = _clean_text(a["campaign"])
        a = _numbers(a, ["attributed_units"], "attribution.csv", allow_blank=("attributed_units",))
        unknown = sorted(set(a["campaign"]) - set(camps["campaign"]))
        if unknown:
            raise InputProblem(
                f"attribution.csv 裡有活動不在 campaigns.csv 裡：{', '.join(unknown[:5])}\n"
                f"請把活動名稱改成跟 campaigns.csv 一樣。不是這次要算的廣告，就把那幾列刪掉。\n"
                f"Campaign(s) in attribution.csv not found in campaigns.csv. Use the same names, or delete those rows."
            )
        if "date" in a.columns:
            d = pd.to_datetime(a["date"], errors="coerce")
            if d.isna().any():
                i = d[d.isna()].index[0]
                raise InputProblem(
                    f"attribution.csv 的 date 欄第 {i + 2} 列看不懂是哪一天：「{a['date'][i]}」。"
                    f"請寫成 2026-01-31 這種格式，或整欄刪掉。\n"
                    f"attribution.csv, row {i + 2}: date not readable (use YYYY-MM-DD, or remove the column)."
                )
            outside = (d < daily["date"].min()) | (d > daily["date"].max())
            if outside.any():
                a = a[~outside]
                notes.append(f"注意：attribution.csv 有 {int(outside.sum())} 列的日期不在 daily.csv 的期間裡，沒有算進去。\n"
                             f"Note: {int(outside.sum())} row(s) in attribution.csv fall outside the dates in daily.csv and were skipped.")
        attribution = a.groupby("campaign", as_index=False)["attributed_units"].sum(min_count=1)
        attribution = attribution[attribution["attributed_units"].notna()]
        _stop_if_more_units_than_clicks(daily, camps, attribution)

    # prices.csv（選填）
    if prices is not None:
        prices["market"] = _clean_text(prices["market"]).str.upper()
        prices = _numbers(prices, ["avg_price"], "prices.csv")
        if prices["market"].duplicated().any():
            raise InputProblem("prices.csv 裡同一個市場出現兩次以上，每個市場只能有一列。\nDuplicate market in prices.csv.")
        no_price = sorted(set(camps["market"]) - set(prices["market"]))
        if no_price:
            notes.append(f"注意：prices.csv 沒有這些市場的售價，銷售額、ROAS、ACOS 會空白：{', '.join(no_price)}\n"
                         f"Note: prices.csv has no price for: {', '.join(no_price)}. Sales, ROAS and ACOS are left blank there.")

    return camps, daily, attribution, prices, notes


def read_benchmarks(path=BENCH_FILE):
    if not os.path.exists(path):
        raise InputProblem(
            "找不到 rates_demo.csv。它要跟 demo.py 放在同一個資料夾。\n"
            "rates_demo.csv must sit next to demo.py."
        )
    b = pd.read_csv(path)
    return {(r.category, r.landing): float(r.units_per_100_amazon_clicks) for r in b.itertuples()}


def estimate_groups(daily, bench, camps=None, attribution=None):
    """每一組（市場 x 廣告類別 x 落地方式）的估計件數。"""
    out = daily.groupby(GROUP, as_index=False)[["clicks", "spend", "amazon_clicks"]].sum()
    out["amazon_units"] = 0.0
    if attribution is not None:
        got = attribution.merge(camps, on="campaign").groupby(GROUP, as_index=False)["attributed_units"].sum()
        out = out.drop(columns="amazon_units").merge(got, on=GROUP, how="outer").fillna(0.0)
        out = out.rename(columns={"attributed_units": "amazon_units"})
    rate = [bench[(c, l)] for c, l in zip(out["category"], out["landing"])]
    out["by_clicks"] = out["amazon_clicks"] * rate / 100.0
    mixed = (2 * out["amazon_units"] * out["by_clicks"]) ** 0.5
    # Amazon 沒記到件數就只用點擊 x 行情；有記到的話，不低於記到的件數
    out["est_units"] = mixed.where(out["amazon_units"] > 0, out["by_clicks"]).clip(lower=out["amazon_units"])
    return out


def pick_reminder(has_data, amazon_units, by_clicks):
    """一個市場最多一句：沒資料 > 可能偏低 > 件數少。"""
    if not has_data:
        return "no_data"
    if 2 * amazon_units > 2 * by_clicks:  # 「歸因 x 2」超過「點擊 x 行情」的兩倍
        return "low"
    if amazon_units < 100:
        return "small"
    return ""


def data_checks(market, camps, attribution, has_data, amazon_units):
    """資料檢查訊息（中、英）：有活動沒對上歸因、或整個市場記到 0 件。會寫進 result.csv。"""
    if not has_data:
        return "", ""
    zh, en = [], []
    names = camps.loc[camps["market"] == market, "campaign"]
    lack = names[~names.isin(attribution["campaign"])].tolist()
    if amazon_units == 0:
        zh.append("Amazon 記到 0 件，所以這個市場只用點擊和行情估，跟沒有 Amazon Attribution 資料一樣，只能參考。"
                  "請確認廣告連結有掛標籤、期間沒拿錯。")
        en.append("Amazon recorded 0 units, so this market uses clicks and benchmarks only, the same as having no "
                  "Amazon Attribution data. Rough reference only. Check that the ad links are tagged and the dates are right.")
    if lack:
        some = ", ".join(lack[:5]) + ("…" if len(lack) > 5 else "")
        zh.append(f"有 {len(lack)} 個活動在 attribution.csv 沒有件數，當成 Amazon 沒記到，請確認不是漏填或名稱沒對上：{some}")
        en.append(f"{len(lack)} campaign(s) have no units in attribution.csv and are treated as 0. "
                  f"Check that none were missed or named differently: {some}")
    return " ".join(zh), " ".join(en)


def compute_market_totals(daily, bench, prices=None, camps=None, attribution=None):
    """每一組先估，再加總到市場。"""
    groups = estimate_groups(daily, bench, camps, attribution)
    out = groups.groupby("market", as_index=False)[
        ["clicks", "amazon_clicks", "spend", "amazon_units", "by_clicks", "est_units"]].sum()
    has = set()
    if attribution is not None:
        has = set(camps.loc[camps["campaign"].isin(attribution["campaign"]), "market"])
    out["reminder"] = [pick_reminder(m in has, a, b)
                       for m, a, b in zip(out["market"], out["amazon_units"], out["by_clicks"])]
    checks = [data_checks(m, camps, attribution, m in has, a) for m, a in zip(out["market"], out["amazon_units"])]
    out["amazon_units"] = out["amazon_units"].where(out["market"].isin(has))
    out["times"] = out["est_units"] / out["amazon_units"].where(out["amazon_units"] > 0)
    out["cpc"] = out["spend"] / out["clicks"].where(out["clicks"] > 0)
    cols = ["market", "clicks", "amazon_clicks", "spend", "cpc", "amazon_units", "est_units", "times"]
    if prices is not None:
        out = out.merge(prices[["market", "avg_price"]], on="market", how="left")
        out["est_sales"] = out["est_units"] * out["avg_price"]
        out["roas"] = out["est_sales"] / out["spend"].where(out["spend"] > 0)
        out["acos_pct"] = out["spend"] / out["est_sales"].where(out["est_sales"] > 0) * 100
        cols += ["est_sales", "roas", "acos_pct"]
    out["note"] = [REMIND[k][0] for k in out["reminder"]]
    out["note_en"] = [REMIND[k][1] for k in out["reminder"]]
    out["check"] = [c[0] for c in checks]
    out["check_en"] = [c[1] for c in checks]
    return out[cols + ["note", "note_en", "check", "check_en"]].sort_values("market").reset_index(drop=True)


def _show(df, period):
    print()
    print("站外還原模型 DEMO 版｜市場合計（粗估）")
    print("Off-Amazon Attribution Recovery Model DEMO | market totals (rough estimate)")
    print(f"期間 Period: {period}")
    print()
    for r in df.itertuples():
        if pd.isna(r.amazon_units):
            print(f"{r.market}：沒有 Amazon Attribution 的資料，改用點擊和行情估 → 估計 {r.est_units:,.1f} 件")
            print(f"{r.market}: no Amazon Attribution data, estimated from clicks and benchmarks -> estimated {r.est_units:,.1f}")
        else:
            zh = "" if pd.isna(r.times) else f"（{r.times:.2f} 倍）"
            en = "" if pd.isna(r.times) else f" ({r.times:.2f}x)"
            print(f"{r.market}：Amazon 記到 {r.amazon_units:,.0f} 件 → 還原後估計 {r.est_units:,.1f} 件{zh}")
            print(f"{r.market}: recorded by Amazon {r.amazon_units:,.0f} -> estimated {r.est_units:,.1f}{en}")
        if r.note:
            print(f"  提醒：{r.note}")
            print(f"  Reminder: {r.note_en}")
        if r.check:
            print(f"  資料檢查：{r.check}")
            print(f"  Data check: {r.check_en}")
    print()
    show = df.drop(columns=["note", "note_en", "check", "check_en"])
    fmt = {"clicks": "{:,.0f}", "amazon_clicks": "{:,.0f}", "spend": "{:,.2f}", "cpc": "{:,.2f}",
           "amazon_units": "{:,.0f}", "est_units": "{:,.1f}", "times": "{:,.2f}", "est_sales": "{:,.2f}", "roas": "{:,.2f}", "acos_pct": "{:,.1f}%"}
    for c, f in fmt.items():
        if c in show:
            show[c] = [("" if pd.isna(v) else f.format(v)) for v in show[c]]
    print(show.to_string(index=False))
    print()
    print("amazon_units＝Amazon Attribution 記到的件數。times＝估計件數是記到件數的幾倍。")
    print("est_units＝估計件數：點擊後 14 天內在 Amazon 買的件數（含同品牌其他商品）。花費和售價要用同一種幣別。")
    print("amazon_units = units recorded by Amazon Attribution. times = est_units / amazon_units.")
    print("est_units = estimated units bought on Amazon within 14 days of a click (incl. same-brand products).")


def main(argv):
    if len(argv) < 2:
        print("用法：python3 demo.py 資料夾\nUsage: python3 demo.py <folder>")
        return 2
    folder = argv[1]
    try:
        bench = read_benchmarks()
        camps, daily, attribution, prices, notes = read_inputs(folder)
    except InputProblem as e:
        print("\n資料有問題，沒辦法算 / Input problem:\n")
        print(str(e))
        return 1
    result = compute_market_totals(daily, bench, prices, camps, attribution)
    period = f"{daily['date'].min().date()} ~ {daily['date'].max().date()}"
    _show(result, period)
    for n in notes:
        print(n)
    out_path = os.path.join(folder, "result.csv")
    result.round(4).to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"\n已寫入 Saved: {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
