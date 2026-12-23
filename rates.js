"use strict";
const el = (id) => document.getElementById(id);
const files = {
  china_govt_bond_daily: "国债日度",
  china_govt_bond_monthly: "国债月末",
  china_lpr_history: "LPR",
  icbc_deposit_history: "工行整存整取",
  icbc_large_cd_history: "工行大额存单",
  china_savings_bond_history: "储蓄国债",
  insurance_research_history: "预定利率研究值",
  insurance_pricing_history: "监管上限",
  insurance_pricing_rules: "定价制度变更",
  china_wealth_management: "理财区间表现",
};
const names = {
  CGB10: "中国国债 · 10年",
  CGB30: "中国国债 · 30年",
  LPR1: "LPR · 1年",
  "LPR5+": "LPR · 5年以上",
  ICBC1: "工行整存整取 · 1年",
  ICBC3: "工行整存整取 · 3年",
  ICBC5: "工行整存整取 · 5年",
  E3: "电子式储蓄国债 · 3年",
  E5: "电子式储蓄国债 · 5年",
  P3: "凭证式储蓄国债 · 3年",
  P5: "凭证式储蓄国债 · 5年",
  RESEARCH: "普通型预定利率研究值",
  CYQ1MA: "中银理财 · 1个月最短持有期纯债 A",
  CYQ3MA: "中银理财 · 3个月最短持有期纯债 A",
  WFCZRK02A: "中银理财 · 稳富纯债日开2号 A",
  WFZQMBY2528: "中银理财 · 固收增强目标盈2025年28期",
};
const notes = {
  CGB10: [
    "中债国债收益率曲线。仅取已结束月份的最后有效交易日，日度最新值另列。",
    "10年期收益率提供中长期融资成本的参照。",
    "收益率下降时，到期资产再投资的票息可能降低，长期保证成本更难覆盖。",
    "比较长期锁息与短期流动性时，需考虑提前卖出债券的价格波动。",
  ],
  CGB30: [
    "中债国债收益率曲线。仅取已结束月份的最后有效交易日，日度最新值另列。",
    "超长期收益率同时反映增长预期、供给与期限溢价。",
    "长久期债券有助于匹配年金负债，利率上行也可能带来更大的估值回撤。",
    "远期养老资金与近期应急金应分开安排，超长债市价对利率更敏感。",
  ],
  LPR: [
    "中国银行历史表，按公布日记录；近期与中国货币网交叉核对。",
    "报价调整通过贷款重定价影响借款成本，合同加点决定实际变化。",
    "长期贷款报价是保险定价机制的参考之一，不能直接推算保单收益。",
    "浮息贷款家庭可按合同重定价日复算月供，再确定长期保费预算。",
  ],
  ICBC: [
    "工行人民币整存整取挂牌调整日；期间没有新增报价点。",
    "挂牌利率下调有助于降低银行负债成本，影响随存款到期逐步显现。",
    "存款续作回报变化会影响储蓄险的相对吸引力，需同时比较退保成本。",
    "按资金使用时间分批到期，并核对网点实际适用利率。",
  ],
  savings: [
    "按发行首日记录票面年利率。财政部、邮储银行或建设银行公告。2022年5月和6月暂停发行。",
    "发行利率反映财政融资条件和居民储蓄选择。",
    "储蓄国债与年金险的现金流和保障功能不同，同期限票息仅作参考。",
    "电子式按年付息，凭证式到期还本付息。提前兑取需按持有期核算。",
  ],
  RESEARCH: [
    "中国保险行业协会例会公告。按公布日期，不补月。",
    "研究值反映长期市场利率与行业资产收益预期。",
    "研究值提供新产品定价参考，监管上限和合同保证利率另行确定。",
    "比较保单时以条款、现金价值和保证利益为准，分红另计。",
  ],
  fund: [
    "中银理财，按产品单列。相邻净值日累计净值比减一，非年化。区间天数不同，不能直接比较。",
    "单只产品的区间表现受利率、信用利差和持仓影响，不能代表全市场。",
    "净值波动可用于观察资产端风险，不能代替保险合同长期保证成本。",
    "核对封闭期及净值回撤，短期涨幅不宜外推为到期收益。",
  ],
};
function csv(text) {
  const lines = text.trim().split(/\r?\n/),
    header = lines.shift().split(",");
  return lines.map((line) => {
    const values = Array.from(
      ("," + line).matchAll(/,(?:"((?:[^"]|"")*)"|([^,]*))/g),
      (m) => (m[1] ?? m[2]).replaceAll('""', '"'),
    );
    if (values.length !== header.length) throw Error("CSV 字段不完整");
    return Object.fromEntries(header.map((k, i) => [k, values[i]]));
  });
}
const esc = (s) =>
  String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll('"', "&quot;");
const link = (r) =>
  '<a target="_blank" rel="noopener" href="' +
  esc(new URL(r.source_url).protocol === "https:" ? r.source_url : "#") +
  '">' +
  esc(r.source) +
  "</a>";
function table(id, rows, fields) {
  el(id).innerHTML =
    '<table class="table"><thead><tr>' +
    Object.keys(fields)
      .map((x) => "<th>" + x + "</th>")
      .join("") +
    "</tr></thead><tbody>" +
    rows
      .map(
        (r) =>
          "<tr>" +
          Object.values(fields)
            .map(
              (f) =>
                "<td>" +
                (f === "link"
                  ? link(r)
                  : esc(typeof f === "function" ? f(r) : r[f])) +
                "</td>",
            )
            .join("") +
          "</tr>",
      )
      .join("") +
    "</tbody></table>";
}
const data = {},
  groups = {};
let period = 12;
function render() {
  const k = el("series").value,
    all = groups[k],
    last = all.at(-1),
    basis = last.start_nav
      ? notes.fund
      : notes[k] ||
        notes[
          k.startsWith("LPR")
            ? "LPR"
            : k.startsWith("ICBC")
              ? "ICBC"
              : "savings"
        ];
  const num = (d) => Number(d.slice(0, 4)) * 12 + Number(d.slice(5, 7));
  const deposit = k.startsWith("ICBC");
  const end = deposit ? asOf : last.date;
  const file = Object.keys(data).find((f) => data[f].includes(last));
  el("related").href = "data/" + file + ".csv";
  el("related").textContent = "下载" + files[file] + " CSV";
  const a = all.filter((r) => !period || num(end) - num(r.date) < period);
  const daily = data.china_govt_bond_daily.findLast((r) => r.indicator === k);
  el("basis").textContent =
    (last.start_nav ? k + " · " : "") +
    basis[0] +
    (daily ? " 最新日值 " + daily.date + " · " + daily.value + "%。" : "") +
    (deposit
      ? " 按数据库日期回看，列出当时适用版本的生效日。连线只连接公告，期间利率未逐日变化。"
      : " 区间截至该序列末次观测，连线仅指示变化方向。");
  el("compare").innerHTML = [0, 1, 3, 5]
    .map((n) => {
      const target = String(+end.slice(0, 4) - n) + end.slice(4);
      const r = deposit
        ? all.findLast((r) => r.date <= target)
        : all.findLast((r) => num(r.date) === num(last.date) - 12 * n);
      return (
        "<div>" +
        (deposit
          ? n
            ? n + "年前"
            : "挂牌年利率"
          : n
            ? n + "年前同月"
            : daily
              ? "最新月末"
              : "末次观测") +
        "<b>" +
        (r ? r.value + "%" : "—") +
        "</b><small>" +
        (r
          ? (deposit ? "生效 " : r.start_date ? r.start_date + " 至 " : "") +
            r.date
          : "当月无记录") +
        "</small></div>"
      );
    })
    .join("");
  el("period")
    .querySelectorAll("button")
    .forEach((b) => b.setAttribute("aria-pressed", +b.value === period));
  el("impact").innerHTML = basis
    .slice(1)
    .map(
      (x, i) =>
        "<p><strong>" +
        ["经济", "保险", "家庭配置"][i] +
        "</strong>　" +
        x +
        "</p>",
    )
    .join("");
  const fields = { 观测日: "date", 数值: (r) => r.value + "%" };
  if (last.batch)
    Object.assign(fields, {
      批次: "batch",
      发行截止: "end_date",
      付息: "payment",
    });
  if (last.start_nav)
    Object.assign(fields, {
      区间起点: "start_date",
      期初累计净值: "start_nav",
      期末累计净值: "end_nav",
    });
  table("records", a.slice().reverse(), { ...fields, 原文: "link" });
  if (!a.length) {
    el("plot").replaceChildren();
    el("reading").textContent =
      "区间内无新挂牌记录，最近一次生效于 " +
      last.date +
      "，可切换至全部历史。";
    el("origin").innerHTML = link(last);
    return;
  }
  const w = Math.max(250, el("plot").clientWidth),
    h = 255,
    start = 62,
    stop = w - 13;
  const ts = a.map((r) => Date.parse(r.date)),
    values = a.map((r) => +r.value);
  const lo = Math.min(...values),
    hi = Math.max(...values),
    margin = Math.max((hi - lo) * 0.13, 0.001);
  const x = (i) =>
    a.length === 1
      ? (start + stop) / 2
      : start + ((stop - start) * (ts[i] - ts[0])) / (ts.at(-1) - ts[0]);
  const y = (v) => 20 + (194 * (hi + margin - v)) / (hi - lo + 2 * margin);
  let svg =
    '<svg viewBox="0 0 ' +
    w +
    " " +
    h +
    '" role="img" aria-label="' +
    names[k] +
    '，可用左右方向键查询" tabindex="0" font-size="11" fill="#495b73">';
  for (let i = 0; i <= 4; i++) {
    const v = hi + margin - (i * (hi - lo + 2 * margin)) / 4;
    svg +=
      '<line x1="' +
      start +
      '" x2="' +
      stop +
      '" y1="' +
      y(v) +
      '" y2="' +
      y(v) +
      '" stroke="#dce4ee"/><text x="0" y="' +
      (y(v) + 4) +
      '">' +
      v.toFixed(hi - lo < 0.1 ? 4 : 3) +
      "%</text>";
  }
  if (a.length > 1)
    svg +=
      '<polyline fill="none" stroke="#1746d1" stroke-width="2" points="' +
      a.map((r, i) => x(i) + "," + y(values[i])).join(" ") +
      '"/>';
  let prev = -100;
  a.forEach((r, i) => {
    svg +=
      '<circle fill="#1746d1" cx="' +
      x(i) +
      '" cy="' +
      y(values[i]) +
      '" r="' +
      (a.length > 100 ? 1.2 : 3) +
      '"/>';
    if ((x(i) - prev > 73 && stop - x(i) > 74) || i === a.length - 1) {
      svg +=
        '<text x="' +
        x(i) +
        '" text-anchor="' +
        (i === a.length - 1 ? "end" : "middle") +
        '" y="239">' +
        r.date.slice(0, 7) +
        "</text>";
      prev = x(i);
    }
  });
  el("plot").innerHTML =
    svg +
    '<circle id="cursor" fill="#fff" stroke="#1746d1" stroke-width="3" r="5"/></svg>';
  let current;
  function show(i) {
    current = i;
    const r = a[i];
    el("cursor").setAttribute("cx", x(i));
    el("cursor").setAttribute("cy", y(values[i]));
    el("reading").textContent =
      (r.start_date ? r.start_date + " 至 " : "") +
      r.date +
      "　" +
      r.value +
      "%　" +
      (r.batch ? r.batch + " · " + r.payment : "") +
      (a.length === 1 ? " 区间仅1条记录，可选全部查看历史" : "");
    el("origin").innerHTML =
      "所选观测来自 " + link(r) + " · " + a.length + " 个观测点";
  }
  show(a.length - 1);
  const chart = el("plot").firstChild;
  chart.setAttribute("aria-label", names[k] + "，可用左右方向键查询");
  function nearest(e) {
    const dx = e.clientX - chart.getBoundingClientRect().left;
    show(
      a.reduce(
        (best, r, i) =>
          Math.abs(x(i) - dx) < Math.abs(x(best) - dx) ? i : best,
        0,
      ),
    );
  }
  chart.onpointermove = chart.onclick = nearest;
  chart.onkeydown = (e) => {
    if (["ArrowLeft", "ArrowRight"].includes(e.key)) {
      e.preventDefault();
      show(
        Math.max(
          0,
          Math.min(a.length - 1, current + (e.key === "ArrowLeft" ? -1 : 1)),
        ),
      );
    }
  };
}
async function init() {
  const manifest = await fetch("data/manifest.json").then((r) => r.json());
  await Promise.all(
    Object.keys(files).map(async (f) => {
      const res = await fetch("data/" + f + ".csv");
      if (!res.ok) throw Error(f + " HTTP " + res.status);
      const rows = csv(await res.text());
      if (
        rows.length !==
        Object.values(manifest.datasets[f]).reduce((s, g) => s + g.rows, 0)
      )
        throw Error(f + " 记录数不符，请刷新");
      data[f] = rows;
    }),
  );
  el("asof").textContent = "数据库日期 " + manifest.as_of;
  el("downloads").innerHTML = Object.entries(files)
    .map(
      ([f, label]) =>
        '<a download href="data/' + f + '.csv">' + label + " CSV</a>",
    )
    .join("");
  for (const [k, name] of Object.entries(names)) {
    const rows = Object.entries(data)
      .filter(([f]) => !f.endsWith("_daily"))
      .flatMap(([, a]) => a.filter((r) => r.indicator === k));
    if (rows.length) {
      groups[k] = rows;
    }
  }
  for (const n of [12, 24, 36, 0]) {
    const b = document.createElement("button");
    b.textContent = n ? n + "个月" : "全部";
    b.value = n;
    b.onclick = () => {
      period = n;
      render();
    };
    el("period").append(b);
  }
  table("cd", data.icbc_large_cd_history, {
    起售: "date",
    截止: "end_date",
    期限: "term",
    起存万元: (r) => +r.minimum_cny / 10000,
    年利率: (r) => r.value + "%",
    条件: "notes",
    销售状态: "sale_status",
    公告: "link",
  });
  table("rules", data.insurance_pricing_rules, {
    公布: "published",
    生效: "date",
    制度原文: "value",
    说明: "notes",
    原文: "link",
  });
  table("caps", data.insurance_pricing_history, {
    公布: "published",
    生效: "date",
    上限: (r) => r.value + "%",
    适用范围: "notes",
    原文: "link",
  });
  table("research", groups.RESEARCH.slice().reverse(), {
    发布日期: "date",
    研究值: (r) => r.value + "%",
    原文: "link",
  });
  asOf = manifest.as_of;
  start();
}
const topics = {
  insurance: [
    "保险定价",
    "从协会研究值看普通型人身险定价方向。实际保证利益以合同为准。",
    ["RESEARCH"],
  ],
  markets: [
    "核心利率",
    "优先看长期国债与寿险定价，再看贷款利率变化。",
    ["CGB30", "CGB10", "RESEARCH", "LPR5+", "LPR1"],
  ],
  bank: [
    "银行与储蓄",
    "比较家庭储蓄选择时，需同时考虑期限、提前支取和购买条件。",
    ["ICBC3", "ICBC1", "ICBC5", "E3", "E5", "P3", "P5"],
  ],
  fund: [
    "固收理财",
    "中银理财四只产品的相邻净值区间表现，未经年化，不能代表全行业。",
    ["CYQ1MA", "CYQ3MA", "WFCZRK02A", "WFZQMBY2528"],
  ],
};
let asOf;
function route() {
  const [key, code] = location.hash.slice(1).split("/");
  const topic = Object.hasOwn(topics, key) ? topics[key] : null;
  const page = topic
    ? key
    : ["news", "download"].includes(key)
      ? key
      : "overview";
  document.querySelectorAll("nav a").forEach((a) => {
    if (a.hash === "#" + page) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  el("news").hidden = page !== "news";
  el("overview").hidden = page !== "overview";
  el("download").hidden = page !== "download";
  el("markets").hidden = !topic;
  document.title =
    (topic
      ? topic[0]
      : page === "overview"
        ? "首页"
        : page === "news"
          ? "保险情报"
          : "数据下载") + "｜INSURANCE INSIGHT";
  if (topic && groups[topic[2][0]]) {
    const [title, desc, keys] = topic;
    el("heading").textContent = title;
    el("intro").textContent = desc;
    el("series").replaceChildren(...keys.map((k) => new Option(names[k], k)));
    el("series").value = keys.includes(code) ? code : keys[0];
    el("extras").hidden = !["insurance", "bank"].includes(page);
    el("bankInfo").hidden = page !== "bank";
    el("insInfo").hidden = page !== "insurance";
    document.querySelectorAll("details").forEach((d) => (d.open = false));
    period = page === "bank" ? 36 : 12;
    render();
  }
  window.scrollTo(0, 0);
}
function start() {
  function dashboard() {
    const month = el("baseline").value === "month";
    const changes = [];
    el("focus").replaceChildren();
    for (const k of ["CGB30", "CGB10", "RESEARCH"]) {
      const research = k === "RESEARCH";
      const series = research
        ? groups[k]
        : data.china_govt_bond_daily.filter((r) => r.indicator === k);
      const last = series.at(-1);
      const prior =
        month && !research
          ? groups[k].findLast(
              (r) => r.date.slice(0, 7) < last.date.slice(0, 7),
            )
          : series.at(-2);
      const delta = prior
        ? Math.round((+last.value - Number(prior.value)) * 10000) / 100
        : null;
      changes.push(delta);
      const a = document.createElement("a");
      a.href = research ? "#insurance/RESEARCH" : "#markets/" + k;
      const label = research
        ? "预定利率研究值"
        : k === "CGB30"
          ? "30年国债"
          : "10年国债";
      const format = (r) => Number(r.value).toFixed(research ? 2 : 4) + "%";
      const direction =
        delta === null
          ? "暂无对照"
          : delta === 0
            ? "持平"
            : (delta < 0 ? "↓ 下降 " : "↑ 上升 ") +
              Math.abs(delta).toFixed(2) +
              " 基点";
      a.innerHTML =
        "<span>" +
        label +
        (research ? " · 季度" : " · 收益率") +
        '</span><strong class="' +
        (delta < 0 ? "down" : delta > 0 ? "up" : "") +
        '">' +
        direction +
        '</strong><div class="movement">' +
        (prior ? format(prior) + "　→" : "") +
        "<b>" +
        format(last) +
        "</b></div><small>" +
        (prior ? prior.date + " → " : "") +
        last.date +
        "　↗</small>";
      if (k === "CGB30") el("bondDate").textContent = last.date + " 国债";
      el("focus").append(a);
    }
    const [long, ten] = changes;
    const verb = (d) =>
      d === null ? "暂无对照" : d < 0 ? "下降" : d > 0 ? "上升" : "持平";
    el("moves").textContent =
      "30年国债收益率" + verb(long) + "，10年期" + verb(ten);
    const spread = long - ten;
    el("takeaway").textContent =
      long === null || ten === null
        ? "缺少同口径对照。"
        : "30年与10年国债利差" +
          (spread === 0
            ? "持平"
            : (spread < 0 ? "收窄" : "扩大") +
              Math.abs(spread).toFixed(2) +
              "个基点") +
          "。" +
          (long < 0
            ? "新配超长期国债能锁定的收益率下降，需关注到期资金的再投资压力。"
            : long > 0
              ? "新配超长期国债可锁定更高收益，同时要关注存量债券价格波动。"
              : "超长期国债收益率持平，仍需跟踪后续变化。");
  }
  el("baseline").onchange = dashboard;
  dashboard();
  el("series").onchange = () => {
    history.replaceState(
      null,
      "",
      location.hash.split("/")[0] + "/" + el("series").value,
    );
    render();
  };
  window.addEventListener("resize", () => {
    if (!el("markets").hidden) render();
  });

  route();
}

window.addEventListener("hashchange", route);
init().catch((e) => {
  route();
  el("asof").textContent = "读取失败 · " + e.message;
  console.error(e);
});
