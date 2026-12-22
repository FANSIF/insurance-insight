"""Second pass: read published CSV and independently match HTML rows."""

import csv, re, json
from decimal import Decimal
from collections import defaultdict
from pathlib import Path
from sources import get, today
from lxml import html
from functools import lru_cache


@lru_cache(None)
def source(url):
    return html.fromstring(get(url)[0].decode("utf8"))


def load(name):
    return list(csv.DictReader(Path("data", name + ".csv").open(encoding="utf-8-sig")))


def check(test, msg):
    if not test:
        raise ValueError(msg)


series = defaultdict(list)
for r in load("china_govt_bond_daily"):
    series[r["indicator"], r["date"][:7]].append(r)
monthly = load("china_govt_bond_monthly")
for r in monthly:
    a = series[r["indicator"], r["month"]]
    check((r["date"], r["value"]) == max((x["date"], x["value"]) for x in a), r)
    check(r["month"] < str(today)[:7], r)
check(len(monthly) == sum(m < str(today)[:7] for k, m in series), "month count")
sample = []
for k in ["CGB10", "CGB30"]:
    rows = [r for r in monthly if r["indicator"] == k]
    for r in (rows[0], rows[-1]):
        src = source(r["source_url"])
        a = src.xpath(
            '//tr[td[1][normalize-space(.)="中债国债收益率曲线"] and td[2][normalize-space(.)=$d]]',
            d=r["date"],
        )
        check(len(a) == 1, r)
        val = a[0].xpath("./td")[-2 if k == "CGB10" else -1].text_content().strip()
        check(val == r["value"], r)
        sample.append((r["date"], k, val))
cm = list(csv.DictReader(open("checks.csv", encoding="utf-8-sig")))
check(len(cm) >= 10, "less than ten cross checks")
lookup = {(r["date"], r["indicator"]): r["value"] for r in load("china_lpr_history")}
for r in cm:
    check(Decimal(lookup[r["date"], r["indicator"]]) == Decimal(r["ChinaMoney"]), r)
for r in load("icbc_deposit_history")[-6:]:
    field = {
        "ICBC1": "zczqOneYear",
        "ICBC3": "zczqThreeYears",
        "ICBC5": "zczqFiveYears",
    }[r["indicator"]]
    val = json.loads(get(r["source_url"])[0])["data"][field]
    check(val == r["value"], r)
    sample.append((r["date"], r["indicator"], val))
for f, groups in json.load(open("data/manifest.json"))["datasets"].items():
    a = load(f)
    check(
        len(a)
        == sum(x["rows"] for x in groups.values())
        == len({(r["date"], r["indicator"]) for r in a}),
        f,
    )
    check(
        all(
            all(
                r[c]
                for c in [
                    "date",
                    "value",
                    "unit",
                    "source",
                    "source_url",
                    "collection_time",
                    "verification_status",
                    "notes",
                ]
            )
            for r in a
        ),
        f,
    )
print("核验通过：月末", len(monthly), "货币网", len(cm), "中债与工行抽查", sample)
