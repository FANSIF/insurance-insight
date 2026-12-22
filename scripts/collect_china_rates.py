#!/usr/bin/env python3
"""Build a provenance-preserving monthly China rates dataset.
Sources: ChinaBond public history endpoint via AKShare; ChinaMoney LPR history page.
No interpolation. Missing observations remain blank and are flagged.
"""
from pathlib import Path
from datetime import date
import pandas as pd
import akshare as ak
import requests
from bs4 import BeautifulSoup

OUT=Path("data"); OUT.mkdir(exist_ok=True)
START="2021-01-01"
END=date.today().isoformat()
rows=[]
# ChinaBond endpoint limits each query to < 1 year; use half-year windows.
periods=[]
for year in range(2021,date.today().year+1):
    periods.extend([(f"{year}-01-01",f"{year}-07-01"),(f"{year}-07-01",f"{year+1}-01-01")])
for start,end in periods:
    if pd.Timestamp(start).date()>date.today(): continue
    end=min(end,END)
    try:
        df=ak.bond_china_yield(start_date=start,end_date=end)
        if df is None or df.empty: raise RuntimeError("empty response")
        df=df[df["曲线名称"].astype(str).str.contains("国债收益率曲线",na=False)].copy()
        df["日期"]=pd.to_datetime(df["日期"],errors="coerce")
        for col in ["10年","30年"]:
            if col not in df: df[col]=pd.NA
        df=df.dropna(subset=["日期"]).sort_values("日期")
        df["month"]=df["日期"].dt.to_period("M")
        df=df.groupby("month",as_index=False).tail(1)
        for _,r in df.iterrows():
            for tenor in ["10年","30年"]:
                v=pd.to_numeric(r[tenor],errors="coerce")
                rows.append({"date":r["日期"].date().isoformat(),"month":str(r["日期"].to_period("M")),
                    "indicator":f"china_govt_bond_{tenor}","value":None if pd.isna(v) else float(v),
                    "unit":"%","source":"https://yield.chinabond.com.cn/cbweb-pbc-web/pbc/historyQuery",
                    "source_method":"AKShare bond_china_yield / CCDC curve","status":"verified_observation" if pd.notna(v) else "missing"})
    except Exception as e:
        print(f"BOND_FETCH_ERROR {start}..{end}: {type(e).__name__}: {e}")

if rows:
    bond=pd.DataFrame(rows)
    bond.to_csv(OUT/"china_govt_bond_monthly.csv",index=False,encoding="utf-8-sig")
else:
    print("NO_BOND_ROWS: do not overwrite existing file")
# LPR historical page from Bank of China reproduces ChinaMoney published quotations.
url="https://www.boc.cn/fimarkets/lilv/fd32/201310/t20131031_2591219.html"
try:
    tables=pd.read_html(url)
    found=[]
    for t in tables:
        cols=" ".join(map(str,t.columns))
        if len(t.columns)>=3:
            for _,r in t.iterrows():
                vals=[str(x).strip() for x in r.tolist()]
                import re
                d=next((x for x in vals if re.fullmatch(r"20\d{2}-\d{2}-\d{2}",x)),None)
                nums=[x for x in vals if re.fullmatch(r"\d+\.\d+%?",x)]
                if d and len(nums)>=2:
                    found.append({"date":d,"indicator":"lpr_1y","value":float(nums[0].replace("%","")),"unit":"%","source":url,"source_method":"Bank of China historical LPR table","status":"verified_secondary_official_bank"})
                    found.append({"date":d,"indicator":"lpr_5y_plus","value":float(nums[1].replace("%","")),"unit":"%","source":url,"source_method":"Bank of China historical LPR table","status":"verified_secondary_official_bank"})
    if found:
        pd.DataFrame(found).drop_duplicates(["date","indicator"]).sort_values(["date","indicator"]).to_csv(OUT/"china_lpr_history.csv",index=False,encoding="utf-8-sig")
    else: print("LPR_PARSE_WARNING: page format changed; retain prior file")
except Exception as e:
    print(f"LPR_FETCH_ERROR: {type(e).__name__}: {e}")
# Manifest with explicit limitations.
manifest={"generated_at":date.today().isoformat(),"period_start":START,"period_end":END,
"frequency":"monthly; last available trading day; no interpolation",
"primary_bond_source":"CCDC / ChinaBond public historical yield curve",
"lpr_source":"Bank of China historical LPR page reproducing ChinaMoney quotations",
"limitations":["ICBC deposit and large-denomination CD history not yet collected",
"savings bonds issue rates require Ministry of Finance issue announcements",
"bank wealth management yield series require a consistent public methodology/provider",
"historical observations missing from source are not imputed"]}
import json
(OUT/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
print("DATA_BUILD_COMPLETE")
