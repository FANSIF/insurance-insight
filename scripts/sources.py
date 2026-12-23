from datetime import date, datetime, timezone, timedelta
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin
import requests, os, hashlib, json, re, time, subprocess
from bs4 import BeautifulSoup

today = datetime.now(timezone(timedelta(hours=8))).date()


def get(u):
    if u.startswith("https://www.ccb.com/") and os.getenv("CCB_ARCHIVE") == "1":
        ref = json.loads((Path(__file__).parent / "archive/ccb.json").read_text())[u]
        body = ref["excerpt"].encode()
        if hashlib.sha256(body).hexdigest() != ref["excerpt_sha256"]:
            raise ValueError("建行归档摘要校验失败")
        return body, ref["collected_at"]

    p = (
        Path(
            os.getenv(
                "CACHE",
                "/tmp/china-rates-"
                + os.getenv("GITHUB_RUN_ID", str(os.getpid()))
                + "-"
                + os.getenv("GITHUB_RUN_ATTEMPT", ""),
            )
        )
        / hashlib.sha256(u.encode()).hexdigest()
    )
    p.parent.mkdir(exist_ok=True)
    if not p.exists():
        for i in range(3):
            try:
                # Retry transient bank timeouts using a different HTTPS stack.
                alternate = i == 1 and u.startswith("https://papi.icbc.com.cn/")
                if not alternate and u.startswith(
                    ("https://papi.icbc.com.cn/", "https://www.ccb.com/")
                ) and os.getenv("BANK_GET"):
                    result = subprocess.run(
                        [os.environ["BANK_GET"], u], capture_output=True, timeout=30
                    )
                    if result.returncode:
                        raise RuntimeError(result.stderr.decode(errors="replace"))
                    content = result.stdout
                else:
                    r = requests.get(u, timeout=25, allow_redirects=not alternate)
                    if alternate and r.status_code != 200:
                        raise RuntimeError(f"ICBC HTTP {r.status_code}")
                    r.raise_for_status()
                    content = r.content
                if not content:
                    raise ValueError("empty response")
                p.write_bytes(content)
                break
            except Exception as exc:
                print(f"{u} 第 {i+1} 次请求失败 {exc}", flush=True)
                if i == 2:
                    raise
                time.sleep(i + 1)
    return p.read_bytes(), datetime.fromtimestamp(
        p.stat().st_mtime, timezone.utc
    ).isoformat(timespec="seconds")


def soup(u):
    return BeautifulSoup(get(u)[0].decode("utf8", "replace"), "lxml")


def pool(fn, items):
    with ThreadPoolExecutor(5) as ex:
        return list(ex.map(fn, items))


def bonds():
    for y in range(2021, today.year + 1):
        for a, b in [("01-01", "06-30"), ("07-01", "12-31")]:
            if f"{y}-{a}" <= str(today):
                yield f'https://yield.chinabond.com.cn/cbweb-pbc-web/pbc/historyQuery?startDate={y}-{a}&endDate={min(str(today),str(y)+"-"+b)}&gjqx=0&qxId=ycqx&locale=cn_ZH'
