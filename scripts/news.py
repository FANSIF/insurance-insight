"""Read public release lists. A missing feed never deletes prior releases."""

import csv, json, re, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta, date
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

now = datetime.now(timezone(timedelta(hours=8)))
feeds = [
    ("国家医保局", "https://www.nhsa.gov.cn/col/col104/index.html", "/art/", "li"),
    ("国家医保局", "https://www.nhsa.gov.cn/col/col14/index.html", "/art/", "li"),
    (
        "中国人民银行",
        "https://www.pbc.gov.cn/goutongjiaoliu/113456/113469/index.html",
        "/goutongjiaoliu/113456/113469/20",
        "td",
    ),
    (
        "中国人寿",
        "https://www.chinalife.com.cn/chinalife/xwzx/gsxw/",
        "/chinalife/20",
        "li",
    ),
    (
        "香港金融管理局",
        "https://www.hkma.gov.hk/chi/news-and-media/press-releases/",
        "/chi/news-and-media/press-releases/20",
        "ul",
    ),
]
# category, relevance, headline filter, industry, client, adviser
topics = {
    "care": (
        "养老与财富",
        9,
        "长期护理|长护险|养老|个人养老金",
        "留意公共照护支付范围如何改变商业护理保障需求。",
        "先核对当地失能评估门槛和服务清单。",
        "逐项比较公共给付与商业护理险的触发条件。",
    ),
    "drug": (
        "医疗与健康",
        10,
        "创新药|商保|商业健康|药品目录",
        "药品准入、价格和支付规则会影响特药责任成本。",
        "目录收录不能保证商业保单赔付。",
        "核对药品通用名、适应症、院外购药和事前授权要求。",
    ),
    "medical": (
        "医疗与健康",
        6,
        "医保钱包|异地就医|分娩|甲状腺癌|医疗服务价格|医疗保险|生育保险|医保支付",
        "基本医保支付和就医路径是估算医疗险自付缺口的基础。",
        "需结合参保地及就医地规则判断实际自付。",
        "区分个人账户支付、统筹报销与商业理赔。",
    ),
    "capital": (
        "保险公司",
        9,
        "保险业机构|金融业机构总资产|险资|偿付能力|分红实现率|结算利率|保费收入|理赔",
        "关注险企资产规模、配置和履约能力的关系。",
        "行业规模或单笔投资不能代表保单回报。",
        "结合偿付能力报告和产品条款解释公司信息。",
    ),
    "macro": (
        "利率与宏观",
        8,
        "金融统计|货币政策执行报告|贷款市场报价|存款准备金|降息|国债收益率|利率调整",
        "信贷与利率环境影响险资再投资机会。",
        "市场变化不会直接改写已有合同的保证利益。",
        "结合长期国债曲线判断利率方向，避免单看一个月。",
    ),
    "hk": (
        "全球保险",
        7,
        "香港年金|退休|保險|基本利率|人民幣央行票據投標結果",
        "观察香港市场的退休需求和资金环境。",
        "跨境规划还需考虑币种、汇率与领取地点。",
        "比较同币种现金流，单列非保证部分。",
    ),
    "rule": (
        "保险监管",
        10,
        "预定利率|最低保证利率|人身保险监管|保险销售",
        "重点观察新产品保证成本和定价空间。",
        "研究值与合同保证利益分别核对。",
        "先确认发文性质、适用险种和生效时间，再解释调整。",
    ),
}


def read(feed):
    source, url, prefix, parent = feed
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=18)
            r.raise_for_status()
            if urlsplit(r.url).hostname != urlsplit(url).hostname:
                raise ValueError("unexpected domain")
            html = re.sub(
                r"<!\[CDATA\[|\]\]>|</?script[^>]*>",
                "",
                r.content.decode("utf8", "replace"),
            )
            soup = BeautifulSoup(html, "html.parser")
            count = 0
            rows = []
            for a in soup.select("a[title][href]"):
                href = a["href"]
                if not href.startswith(prefix):
                    continue
                box = a.find_parent(parent)
                if not box:
                    continue
                d = re.search(
                    r"(20\d\d)[年-](\d{1,2})[月-](\d{1,2})(?!\d)",
                    box.get_text(" ", strip=True),
                )
                if not d:
                    continue
                day = date(*map(int, d.groups()))
                if day > now.date():
                    continue
                count += 1
                title = " ".join(a["title"].split())
                for key, (_, _, pattern, *_) in topics.items():
                    if re.search(pattern, title) and (now.date() - day).days <= 365:
                        rows.append(
                            dict(
                                date=str(day),
                                title=title,
                                url=urljoin(url, href),
                                source=source,
                                topic=key,
                                feed=url,
                                checked=now.isoformat(timespec="seconds"),
                            )
                        )
                        break
            if not count:
                raise ValueError("未解析到带日期的公告")
            print(url, count, "匹配", len(rows), flush=True)
            return rows
        except Exception as e:
            print(url, attempt + 1, str(e), flush=True)
            if attempt < 2:
                time.sleep(2)
    return None


def main():
    path = Path("data/news.json")
    old = json.loads(path.read_text()) if path.exists() else {"items": []}
    items = {r["url"]: r for r in old["items"]}
    titles = {re.sub(r"\W", "", r["title"]) for r in items.values()}
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(read, feeds))
    incoming = [r for group in results if group for r in group]
    for f in ["insurance_pricing_rules", "insurance_research_history"]:
        with open("data/" + f + ".csv", encoding="utf-8-sig") as stream:
            for r in csv.DictReader(stream):
                research = r["indicator"] == "RESEARCH"
                incoming.append(
                    dict(
                        date=r.get("published") or r["date"],
                        title=(
                            (
                                r["date"][:7]
                                + " 普通型人身保险预定利率研究值 "
                                + r["value"]
                                + "%"
                            )
                            if research
                            else r["value"]
                        ),
                        source=r["source"],
                        url=r["source_url"],
                        topic="rule",
                        feed=f,
                        checked=r["collection_time"],
                    )
                )
    for row in incoming:
        key = re.sub(r"\W", "", row["title"])
        if row["url"] not in items and key not in titles:
            items[row["url"]] = row
            titles.add(key)
    failed = [f[1] for f, r in zip(feeds, results) if r is None]
    if len(failed) == len(feeds):
        raise RuntimeError("所有在线来源失败")
    out = dict(
        as_of=str(now.date()),
        failed=failed,
        topics=topics,
        items=sorted(items.values(), key=lambda r: r["date"], reverse=True),
    )
    assert all(
        r["url"].startswith("https://") and r["topic"] in topics for r in items.values()
    )
    print("归档", len(items), "新增", len(items) - len(old["items"]), "失败", failed)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    if failed:
        sys.exit(2)


if __name__ == "__main__":
    main()
