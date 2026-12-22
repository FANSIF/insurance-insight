"""Run from repository root. Validate before publishing. No interpolation."""

from sources import (
    get,
    soup,
    bonds,
    pool,
    today,
    Path,
    datetime,
    date,
    timezone,
    json,
    re,
    urljoin,
    timedelta,
)
from decimal import Decimal as D
from collections import defaultdict
import csv, sys, tempfile, shutil, calendar, os

OUT = Path("data")
here = Path(__file__).parent
now = str(today)
month = now[:7]
daily = "china_govt_bond_daily"
monthly = "china_govt_bond_monthly"
lpr = "china_lpr_history"
dep = "icbc_deposit_history"
sav = "china_savings_bond_history"
ins = "insurance_research_history"
wm = "china_wealth_management"
boc = "https://www.boc.cn/fimarkets/lilv/fd32/201310/t20131031_2591219.html"
cm = "https://www.chinamoney.com.cn/ags/ms/cm-u-bk-currency/LprHis"
ic = "https://papi.icbc.com.cn/interestRate/deposit/queryRMBDeposit"
ia = "https://www.iachina.cn/module/web/jpage/dataproxy.jsp?page=1&webid=1&path=/&columnid=22&unitid=2849&permissiontype=0&startrecord=1&endrecord=100&perpage=10"
ps = "https://www.psbc.com/cn/grfw/tzlc/gz/gzcpfwgg/index.html"
nav_api = "https://www.bocwm.cn/webApi/cms/productNetWorth/getNetWorthImageByCode?productCode="
funds = {
    "CYQ1MA": "1个月最短持有期纯债 A",
    "CYQ3MA": "3个月最短持有期纯债 A",
    "WFCZRK02A": "稳富纯债日开2号 A",
    "WFZQMBY2528": "稳富固收增强目标盈封闭式2025年28期",
}
nav_duplicates = {}
cols = "date indicator value unit source source_url collection_time verification_status notes".split()
db = defaultdict(dict)
seen = set()
errors = []
checks = []


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def add(file, d, k, v, src, u, note, status="official_source_checked", **kw):
    date.fromisoformat(d)
    require(
        d <= now and (file == rules or D("-5") < D(v) < D("20")), f"异常值 {d} {k} {v}"
    )
    key = (d, k)
    require((file, key) not in seen, f"源内重复 {file} {key}")
    seen.add((file, key))
    row = dict(
        zip(
            cols,
            [
                d,
                k,
                v,
                "政策原文" if file == rules else "%",
                src,
                u,
                get(u)[1],
                status,
                note,
            ],
        ),
        **kw,
    )
    old = db[file].get(key)
    if old:
        require(
            (old["value"] == v if file == rules else D(old["value"]) == D(v)),
            f'历史冲突 {key} {old["value"]} vs {v}',
        )
        if old["source_url"].split("&endDate")[0] == u.split("&endDate")[0] and all(
            old.get(c) == a for c, a in kw.items()
        ):
            return
    db[file][key] = row


def tables(u):
    for tr in soup(u).select("tr"):
        yield [x.get_text(strip=True) for x in tr.select("td,th")]


def bond(u):
    rows = list(tables(u))
    require(
        ["曲线名称", "日期", "3月", "6月", "1年", "3年", "5年", "7年", "10年", "30年"]
        in rows,
        "中债表头变化",
    )
    lo, hi = re.findall(r"\d{4}-\d\d-\d\d", u)
    days = []
    for a in rows:
        if not a or a[0] != "中债国债收益率曲线":
            continue
        require(len(a) == 10 and lo <= a[1] <= hi, "中债列数或日期错误")
        days.append(a[1])
        for k, v in zip(["CGB10", "CGB30"], a[-2:]):
            add(daily, a[1], k, v, "中债", u, "中债国债收益率曲线，年收益率")
    require(days or (today - date.fromisoformat(lo)).days < 10, "中债空表")
    print(lo, hi, len(days), "中债日期")


def loan(u):
    for a in tables(u):
        if (
            len(a) == 3
            and re.fullmatch(r"20\d\d-\d\d-\d\d", a[0])
            and a[0] >= "2019-08-20"
        ):
            for k, v in zip(["LPR1", "LPR5+"], a[1:]):
                add(
                    lpr,
                    a[0],
                    k,
                    v.rstrip("%"),
                    "中国银行转载全国银行间同业拆借中心",
                    u,
                    "改革后公布日，LPR5+ 为5年期以上",
                    "bank_table_checked",
                )
    require(any(f == lpr for f, key in seen), "LPR空表")


def compare(u):
    a = json.loads(get(u)[0])["records"]
    require(len(a) >= 5, "货币网有效报价不足5期")
    for x in a:
        for k, c in [("LPR1", "1Y"), ("LPR5+", "5Y")]:
            key = (x["showDateCN"], k)
            require(
                key in db[lpr] and D(db[lpr][key]["value"]) == D(x[c]),
                f"货币网交叉检查失败 {key}",
            )
            checks.append([*key, db[lpr][key]["value"], x[c], u, get(u)[1]])


def deposits(u):
    ds = json.loads(get(u)[0])["data"]
    require(len(ds) >= 8, "工行调整日列表不完整")
    for d in ds:
        if d < "2015-10-24":
            continue
        link = ic + "Info?type=CH&date=" + d
        x = json.loads(get(link)[0])["data"]
        for k, c in zip("135", ["OneYear", "ThreeYears", "FiveYears"]):
            add(
                dep,
                d,
                "ICBC" + k,
                x["zczq" + c],
                "中国工商银行",
                link,
                "人民币定期整存整取挂牌年利率；非专享或网点实际成交。2015年为窗口前基准。",
            )


def research(u):
    t = soup(u).get_text(strip=True)
    d = (
        datetime.strptime(re.search(r"20\d\d年\d+月\d+日", t)[0], "%Y年%m月%d日")
        .date()
        .isoformat()
    )
    v = re.search(r"普通型人身保险产品预定利率研究值为([\d.]+)\s*%", t)
    require(v, "未见明确研究值")
    add(
        ins,
        d,
        "RESEARCH",
        v[1],
        "中国保险行业协会",
        u,
        "普通型人身保险产品预定利率研究值，公告日；非上限",
    )


def savings(u):
    t = re.sub(r"\s+", "", soup(u).get_text(strip=True))
    bank = "psbc" in u
    if "www.ccb.com" in u and os.getenv("CCB_ARCHIVE") == "1":
        print("建行历史公告使用已保存原文节选，非联网重取", u)
    kind = re.search("储蓄国债[（(](电子式|凭证式)[）)]", t)[1]
    d = re.search(
        r"(?:发行期为|将于)(20\d\d)年(\d+)月(\d+)日至(?:20\d\d年)?(?:\d+月)?(\d+)日", t
    )
    if "www.ccb.com" in u:
        year = re.search(r"(20[0-9]{2})年第[一二三四五六七八九十]+期", t)[1]
        d = re.search(r"将于([0-9]+)月([0-9]+)日至([0-9]+)月([0-9]+)日", t)
        require(d[1] == d[3], "跨月发行需复核")
        y, m, a, b = map(int, [year, d[1], d[2], d[4]])
    else:
        y, m, a, b = map(int, d.groups())
    rates = re.findall(
        r"(第[一二三四五六七八九十]+期)(?:国债|[（(](?:国债|券种)代码：?\d+）[^；]{1,60}，)?期限([35])年，票面年?利率为?([\d.]+)%",
        t,
    )
    if "www.ccb.com" in u:
        rates = re.findall(
            r"(第[一二三四五六七八九十]+期)储蓄国债（"
            + kind
            + r"）期限为([35])年，票面年利率([0-9.]+)%",
            t,
        )
    if not rates:
        rates = re.findall(
            r"(第[一二三四五六七八九十]+期)为([35])年期[^；]{1,35}票面年利率([0-9.]+)[％%]",
            t,
        )
    require([r[1] for r in rates] == ["3", "5"], "储蓄国债期限或批次解析失败")
    for batch, k, v in rates:
        add(
            sav,
            str(date(y, m, a)),
            ("E" if kind == "电子式" else "P") + k,
            v,
            "邮储银行" if bank else ("建设银行" if "www.ccb.com" in u else "财政部"),
            u,
            kind + "，个人，持有到期",
            status=(
                "archived_official_excerpt"
                if "www.ccb.com" in u and os.getenv("CCB_ARCHIVE") == "1"
                else "official_source_checked"
            ),
            batch=str(y) + "年" + batch,
            end_date=str(date(y, m, b)),
            payment="按年付息" if kind == "电子式" else "到期一次还本付息",
        )


def fund(u):
    k = u.split("=")[-1]
    data = json.loads(get(u)[0])
    require(data["result"] and str(data["code"]) == "200", "中银理财返回失败")
    pts = {}
    repeats = []
    for d, v in zip(data["dateList"], data["cumulativeNetWorthList"], strict=True):
        date.fromisoformat(d)
        require(d <= now and D(v) > 0, "净值日期或取值异常")
        if d in pts:
            require(pts[d] == v, "重复日期存在净值冲突 " + d)
            repeats.append(d)
        pts[d] = v
    nav_duplicates[k] = repeats
    print(k, "相同日期同值去重", len(repeats))
    require(len(pts) >= 2, "无足够的累计净值")
    dates = sorted(pts)
    for a, b in zip(dates, dates[1:]):
        v = str(((D(pts[b]) / D(pts[a]) - 1) * 100).quantize(D(".000001")))
        if (b, k) in db[wm]:
            old = db[wm][b, k]
            require(
                (a, pts[a], pts[b])
                == (old["start_date"], old["start_nav"], old["end_nav"]),
                "历史区间或原始净值变更 " + b,
            )
            if old["source"] == "中国银行披露中银理财":
                require(
                    (D(old["value"]) == D(v)),
                    "旧理财收益冲突",
                )
                seen.add((wm, (b, k)))
                continue
        add(
            wm,
            b,
            k,
            v,
            "中银理财",
            u,
            funds[k] + "；相邻净值日累计净值比减一，非年化，非行业平均",
            "derived_from_nav",
            start_date=a,
            start_nav=pts[a],
            end_nav=pts[b],
        )


def run(fn, u):
    try:
        fn(u)
    except Exception as e:
        msg = f"{fn.__name__} {u}: {type(e).__name__}: {e}"
        errors.append(msg)
        print(msg, file=sys.stderr)


def discover(u):
    if u == ia:
        pairs = re.findall('href="(/art/[^"]+)">([^<]*)', get(u)[0].decode())
        links = {
            urljoin(u, h)
            for h, t in pairs
            if "利率研究专家咨询委员会例会" in t and h >= "/art/2026/"
        }
        require(pairs, "协会索引为空")
        for link in sorted(links - existing_research):
            run(research, link)
    else:
        links = [
            urljoin(u, a["href"])
            for a in soup(u).select('a[href^="./20"]')
            if "储蓄国债" in a.text and "销售公告" in a.text
        ]
        require(links, "邮储索引为空")
        for link in set(links):
            if link.split("/")[-2] > "202611":
                run(savings, link)


cap = "insurance_pricing_history"
cd = "icbc_large_cd_history"
doc = (
    "https://v.icbc.com.cn/userfiles/Resources/ICBC/grjr/download/2021/grdecd202201.doc"
)
reg = "https://www.nfra.gov.cn/cn/static/data/DocInfo/SelectByDocId/data_docId=1175200.json"


rules = "insurance_pricing_rules"
rule_text = {
    "359800": (
        "ORD_rule",
        "普通型人身保险预定利率由保险公司按照审慎原则自行决定",
        "保监发〔2013〕62号。高于评估利率上限的普通型产品需审批。",
    ),
    "359811": (
        "UL_rule",
        "万能型人身保险的最低保证利率由保险公司按照审慎原则自行决定",
        "保监发〔2015〕19号。高于评估利率上限须审批。",
    ),
    "359817": (
        "DIV_rule",
        "分红型人身保险的预定利率由保险公司按照审慎原则自行决定",
        "保监发〔2015〕93号。备案与审批分界不作为产品硬上限。",
    ),
    "1206222": (
        "UL_rule",
        "可以对万能险最低保证利率设置保证期间，保证期满以后可以合理调整最低保证利率",
        "加强万能型人身保险监管通知。对既有业务另有过渡安排。",
    ),
}


def rule(u):
    from bs4 import BeautifulSoup

    r = json.loads(get(u)[0])["data"]
    t = re.sub(r"\s+", "", BeautifulSoup(r["docClob"], "lxml").get_text(strip=True))
    idx = str(r["docId"])
    key, quote, note = rule_text[idx]
    require(quote in t, "监管原文变动")
    dates = re.findall(r"自(20\d+年\d+月\d+日)起(?:实施|施行)", t)
    require(len(dates) == 1, "实施日不唯一")
    d = datetime.strptime(dates[0], "%Y年%m月%d日").date().isoformat()
    src = "中国保监会" if idx.startswith("359") else "国家金融监督管理总局"
    published = r["publishDate"][:10]
    add(rules, d, key, quote, src, u, note, published=published)
    if idx == "359800":
        v = re.search(
            r"分红型人身保险的预定利率、万能型人身保险的最低保证利率不得高于([0-9.]+)%",
            t,
        )[1]
        for k, kind in [("DIV", "分红型预定利率"), ("UL", "万能型最低保证利率")]:
            add(
                cap,
                d,
                k,
                v,
                src,
                u,
                "保监发〔2013〕62号 " + kind + "上限，后续改革见制度事件表",
                published=published,
            )


def pricing(u):
    from bs4 import BeautifulSoup

    r = json.loads(get(u)[0])["data"]
    t = BeautifulSoup(r["docClob"], "lxml").get_text(strip=True)
    require("金发〔2024〕18号" in t, "监管文号变化")
    for k, kind, rule in [
        ("ORD", "普通型", "预定"),
        ("DIV", "分红型", "预定"),
        ("UL", "万能型", "最低保证"),
    ]:
        pos = t.index("新备案的" + kind + "保险产品" + rule + "利率上限为")
        when = re.findall(r"自(20\d+年\d+月\d+日)起", t[:pos])[-1]
        d = datetime.strptime(when, "%Y年%m月%d日").date().isoformat()
        v = re.search(r"上限为([0-9.]+)%", t[pos:])[1]
        add(
            cap,
            d,
            k,
            v,
            "国家金融监督管理总局",
            u,
            "金发〔2024〕18号 新备案"
            + kind
            + rule
            + "利率上限；历史生效事件，不代表当前值",
            published=r["publishDate"][:10],
        )


def certificates(u):
    t = get(u)[0].decode("utf-16-le", "ignore")
    items = t.split("产品名称\x07")[1:]
    require(len(items) == 6, "工行DOC版本变化")
    for i, z in enumerate(items, 1):
        name = z.split("\x07")[0]

        def field(k):
            return z.split(k + "\x07")[1].split("\x07")[0]

        require(field("发行期") == "2022年01月01日-2022年12月31日", "发行期变动")
        amt = field("产品起存金额")
        tiers = dict(
            (term, m) for m, term in re.findall(r"(\d+)万元（(\d+年)期）", amt)
        )
        for term, v in zip(
            field("产品期限").split("/"), field("产品利率").split("/"), strict=True
        ):
            threshold = tiers.get(term, amt.split("万元")[0])
            add(
                cd,
                "2022-01-01",
                f"CD{i}_{term}",
                v.rstrip("%"),
                "中国工商银行",
                u,
                name + "，购买当日起息；" + amt,
                term=term,
                minimum_cny=str(int(threshold) * 10000),
                end_date="2022-12-31",
                sale_status="公告发行期已结束，实际售罄日未知",
            )


def months(start, end):
    y, m = map(int, start.split("-"))
    while f"{y:04}-{m:02}" <= end:
        yield f"{y:04}-{m:02}"
        y, m = y + m // 12, m % 12 + 1


def read(file):
    p = OUT / (file + ".csv")
    if not p.exists():
        return []
    return list(csv.DictReader(p.open(encoding="utf-8-sig")))


def assess():
    stats = {}
    for f in files:
        group = defaultdict(list)
        for key, row in sorted(db[f].items()):
            group[key[1]].append(row)
        if not group:
            errors.append(f + " 空库")
        stats[f] = {}
        for k, rows in group.items():
            mm = [r["date"][:7] for r in rows]
            fixed = f in [daily, monthly, lpr]
            start = {
                daily: "2021-01",
                monthly: "2021-01",
                lpr: "2019-08",
                ins: "2025-01",
                wm: mm[0],
                cap: "2013-08",
                rules: "2013-08",
            }.get(f, "2021-01")
            end = (
                mm[-1]
                if f == wm
                else (
                    str(today.replace(day=1) - timedelta(days=1))[:7]
                    if f == monthly
                    else month
                )
            )
            span = set(months(start, end))
            missing = sorted(span - set(mm))
            anomalies = []
            for i, r in enumerate(rows):
                if (
                    f != rules
                    and not -5 < float(r["value"]) < 20
                    or (
                        i
                        and f in [daily, lpr]
                        and abs(D(r["value"]) - D(rows[i - 1]["value"])) > 1
                    )
                ):
                    anomalies.append(r["date"])
            dup = len(mm) - len(set(mm)) if f in [monthly, lpr] else None
            if anomalies or dup or (fixed and any(m < month for m in missing)):
                errors.append(f"{k} 异常{anomalies} 重月{dup} 无观测{missing}")
            stats[f][k] = dict(
                rows=len(rows),
                first=rows[0]["date"],
                last=rows[-1]["date"],
                period=[start, end],
                coverage=f"{len(span)-len(missing)}/{len(span)}",
                no_observation=missing,
                duplicate_keys=0,
                duplicate_months=dup,
                anomalies=anomalies,
                sources=sorted({r["source"] for r in rows}),
            )
        print(f, len(db[f]), min(db[f], default=[""])[0], max(db[f], default=[""])[0])
    return stats


files = [daily, monthly, lpr, dep, sav, ins, cap, cd, wm, rules]


def main():
    global existing_research
    old_lpr = []
    for f in files:
        for r in read(f):
            if "source_url" not in r and f == lpr:
                old_lpr.append(r)
                continue
            key = (r["date"], r["indicator"])
            require(
                key not in db[f] and set(cols) <= r.keys(),
                f"已有重复或未知格式 {f} {key}",
            )
            db[f][key] = r
    full = "--full" in sys.argv or not db[daily]
    existing_research = set((here / "research_urls.txt").read_text().split())
    jobs = [
        (bond, u)
        for u in bonds()
        if full or u.split("endDate=")[1][:10] >= str(today - timedelta(days=35))
    ]
    jobs.extend(
        [
            (loan, boc),
            (deposits, ic + "DateList?type=CH"),
            (discover, ia),
            (discover, ps),
            *((fund, nav_api + k) for k in funds),
        ]
    )
    for fn, urls, f in [
        (research, existing_research, ins),
        (savings, (here / "savings_urls.txt").read_text().split(), sav),
        (pricing, [reg], cap),
        (rule, [reg.replace("1175200", idx) for idx in rule_text], rules),
        (certificates, [doc], cd),
    ]:
        known = {r["source_url"] for r in db[f].values()}
        jobs.extend((fn, u) for u in urls if full or u not in known)
    previous = {f: set(db[f]) for f in files}
    pool(lambda pair: run(*pair), jobs)
    for f in files:
        fetched = {key for name, key in seen if name == f}
        print(f, "本次源记录", len(fetched), "新增", len(fetched - previous[f]))
        if f in (lpr, dep, wm, daily):
            expected = previous[f]
            if f == daily and not full:
                start = min(
                    u.split("startDate=")[1][:10] for fn, u in jobs if fn == bond
                )
                expected = {key for key in expected if key[0] >= start}
            if expected - fetched:
                errors.append(f"{f} 源表遗漏已有记录 {len(expected-fetched)} 条")
    if db[daily] and (today - date.fromisoformat(max(db[daily])[0])).days > 12:
        errors.append("中债最新观测已超过12天，请核对节假日或数据源")

    run(compare, cm)
    for r in old_lpr:
        k = (r["date"], {"lpr_1y": "LPR1", "lpr_5y_plus": "LPR5+"}[r["indicator"]])
        require(D(db[lpr][k]["value"]) == D(r["value"]), f"旧LPR不匹配 {k}")
    print("旧LPR核对", len(old_lpr), "货币网交叉核对", len(checks))
    latest = {}
    for (d, k), r in sorted(db[daily].items()):
        latest[d[:7], k] = r
    new = {}
    for (m, k), r in latest.items():
        if m == month:
            continue
        new[r["date"], k] = dict(r, notes="已结束月份最后一个中债有效观测日", month=m)
    for (d, k), r in db[monthly].items():
        require(
            (d, k) in new and new[d, k]["value"] == r["value"],
            f"月末变动，需复核 {d} {k}",
        )
    db[monthly] = new
    stats = assess()
    if errors:
        print(json.dumps(dict(errors=errors, stats=stats), ensure_ascii=False))
        sys.exit(1)
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        for f in files:
            rows = [r for _, r in sorted(db[f].items())]
            with (stage / (f + ".csv")).open(
                "w", encoding="utf-8-sig", newline=""
            ) as out:
                w = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
        with open("checks.csv", "w", encoding="utf-8-sig", newline="") as o:
            w = csv.writer(o)
            w.writerow(["date", "indicator", "BOC", "ChinaMoney", "url", "checked_at"])
            w.writerows(checks)
        manifest = dict(
            as_of=now,
            datasets=stats,
            identical_source_duplicates=dict(sorted(nav_duplicates.items())),
            checks=len(checks),
            errors=[],
            limitations="详见 QUALITY.md。无观测月对事件序列不等于漏采。当月未结束不生成月末值。",
        )
        (stage / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
        )
        for p in stage.iterdir():
            dest = OUT / p.name
            if not dest.exists() or p.read_bytes() != dest.read_bytes():
                shutil.copyfile(p, dest)


if __name__ == "__main__":
    main()
