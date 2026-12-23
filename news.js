"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  function node(tag, text, cls) {
    const n = document.createElement(tag);
    if (text) n.textContent = text;
    if (cls) n.className = cls;
    return n;
  }
  async function load() {
    const res = await fetch("data/news.json", { cache: "no-cache" });
    if (!res.ok) throw Error("HTTP " + res.status);
    const { items, topics, failed, as_of } = await res.json();
    const categories = [...new Set(Object.values(topics).map((t) => t[0]))];
    const category = (r) => topics[r.topic][0];
    $("newsStatus").textContent =
      "最近检查 " +
      as_of +
      "　·　" +
      items.length +
      " 条归档" +
      (failed.length ? "　·　未能更新 " + failed.join("、") : "");
    function explain(r) {
      const panel = node("details", null, "plain");
      panel.append(
        node(
          "summary",
          r.plain ? "大白话解读 · " + r.plain[0] : "背景知识 · " + category(r),
        ),
      );
      const lines = r.plain
        ? r.plain.slice(1)
        : [
            {
              macro:
                "看经济数据先问三件事。是总余额还是本期新增？比的是上个月还是去年同期？变化的是融资数量还是利率？",
              care: "护理保障通常关注能否独立完成日常活动。领取条件、评估标准和给付期限要分开看。",
              medical:
                "就医费用里，医保统筹报销、个人账户付款和现金自付是不同项目。先看结算单，再查商业险能报哪些费用。",
              drug: "药品获批上市、进入医院采购平台、纳入支付范围是不同环节。判断能否理赔时要查具体保单。",
              rule: "研究值是行业定价参考，监管上限约束适用产品的定价。已买保单的保证利益要看合同。重点核对生效日及新旧产品适用范围。",
              hk: "跨境保险要区分缴费、领取和实际消费的币种，汇率变化会影响最终购买力。",
              capital:
                "保费收入表示收进多少保费，利润还要扣除赔付、费用等。两者都不能直接用来推算保单分红。",
            }[r.topic],
          ];
      if (!r.plain) panel.append(node("small", "通用概念，尚未逐篇解读。"));
      for (const line of lines) panel.append(node("p", line));
      return panel;
    }
    function story(r) {
      const [label, , , industry, client, adviser] = topics[r.topic];
      const card = node("details", null, "story");
      const head = node("summary");
      head.append(
        node("small", r.date + "　" + label + "　·　" + r.source),
        node("strong", r.title),
      );
      card.append(head);
      const body = node("div");
      if (r.brief) body.append(node("p", r.brief));
      else if (r.topic !== "rule")
        body.append(node("small", "仅摘录发布标题，详情请查原文。"));
      body.append(explain(r));
      const a = node("a", "查看原文 ↗", "action");
      const url = new URL(r.url);
      if (url.protocol !== "https:") throw Error("来源地址异常");
      a.href = url;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      body.append(
        a,
        node(
          "h4",
          r.insight ? "保险视角 · 本文解读" : "保险视角 · 按主题提供的阅读提示",
        ),
      );
      (r.insight || [industry, client, adviser]).forEach((text, i) => {
        const p = node("p");
        p.append(node("b", ["行业　", "客户　", "从业者　"][i]), text);
        body.append(p);
      });
      card.append(body);
      return card;
    }
    const age = (r) => (Date.parse(as_of) - Date.parse(r.date)) / 86400000;
    const score = (r) => topics[r.topic][1] + (r.brief ? 2 : 0) - age(r) * 0.45;
    const sorted = items
      .filter((r) => age(r) <= 30)
      .sort((a, b) => score(b) - score(a));
    const picker = $("preferred");
    for (const c of categories) picker.add(new Option(c + "优先", c));
    try {
      const saved = localStorage.getItem("brief-topic");
      if (categories.includes(saved)) picker.value = saved;
    } catch {}
    function briefing() {
      const recent = sorted.filter((r) => age(r) >= 0);
      const top = recent.find((r) => r.insight && age(r) <= 7) || recent[0];
      $("edition").textContent =
        "新闻检查 " +
        as_of +
        " · 当日收录 " +
        recent.filter((r) => r.date === as_of).length +
        " 条" +
        (failed.length ? " · 部分来源失败" : "");
      if (!top) {
        $("lead").textContent = "近30天无新公告，可查阅全部情报。";
        $("highlights").replaceChildren();
        return;
      }
      const lead = $("lead");
      const title = top.url.endsWith("art_104_23732.html")
        ? "创新药挂网后，医疗险就能报销吗？"
        : top.title;
      lead.replaceChildren(
        node("small", "重点追踪　 /　" + top.source + "　" + top.date),
        node("h2", title),
      );
      if (top.brief) lead.append(node("p", top.brief));
      const insight = top.insight || topics[top.topic].slice(3);
      for (const [label, idx] of [
        ["保险影响", 0],
        ["客户关心", 1],
        ["跟进建议", 2],
      ]) {
        const p = node("p");
        p.append(node("b", label + "　"), insight[idx]);
        lead.append(p);
      }
      const link = node("a", "阅读发布原文 ↗");
      if (new URL(top.url).protocol !== "https:") throw Error("来源地址异常");
      link.href = top.url;
      link.target = "_blank";
      link.rel = "noopener";
      lead.append(explain(top), link);
      const chosen = [],
        seen = new Set();
      const rest = recent.filter((r) => r !== top);
      const pref = picker.value;
      if (pref) {
        const preferred = items
          .filter((r) => category(r) === pref && r !== top)
          .slice(0, 2);
        for (const r of preferred) {
          chosen.push(r);
          seen.add(pref);
        }
      }
      for (const r of rest) {
        if (!seen.has(category(r)) && chosen.length < 4) {
          chosen.push(r);
          seen.add(category(r));
        }
      }
      for (const r of rest)
        if (chosen.length < 4 && !chosen.includes(r) && r.topic !== top.topic)
          chosen.push(r);
      for (const r of rest)
        if (chosen.length < 4 && !chosen.includes(r)) chosen.push(r);
      $("highlights").replaceChildren(
        ...chosen.map((r) => {
          const card = story(r),
            head = card.querySelector("summary");
          if (age(r) > 30) head.querySelector("small").prepend("历史回顾 · ");
          if (r.insight) head.append(node("span", r.insight[1]));
          return card;
        }),
      );
    }
    picker.onchange = () => {
      try {
        localStorage.setItem("brief-topic", picker.value);
      } catch {}
      briefing();
    };
    briefing();
    for (const c of categories) $("category").add(new Option(c, c));
    for (const m of new Set(items.map((r) => r.date.slice(0, 7))))
      $("months").add(new Option(m, m));
    let limit = 10;
    function filter() {
      const q = $("search").value.trim().toLowerCase();
      const matches = items.filter(
        (r) =>
          (!$("category").value || category(r) === $("category").value) &&
          r.date.startsWith($("months").value) &&
          [r.title, r.source, r.brief, ...(r.plain || []), category(r)]
            .join(" ")
            .toLowerCase()
            .includes(q),
      );
      $("matches").textContent = "找到 " + matches.length + " 条";
      $("stories").replaceChildren(...matches.slice(0, limit).map(story));
      $("more").hidden = matches.length <= limit;
    }
    $("more").onclick = () => {
      limit += 10;
      filter();
    };
    $("filters").oninput = () => {
      if (location.hash === "#news/social-financing")
        history.replaceState(null, "", "#news");
      limit = 10;
      filter();
    };
    $("clear").onclick = () => {
      if (location.hash === "#news/social-financing")
        history.replaceState(null, "", "#news");
      for (const id of ["search", "months", "category"]) $(id).value = "";
      limit = 10;
      filter();
    };
    function openReport() {
      if (location.hash !== "#news/social-financing") {
        filter();
        return;
      }
      const report = items.find((r) => r.url.includes("2026121415432414320"));
      if (!report) {
        filter();
        return;
      }
      $("category").value = $("months").value = "";
      $("search").value = report.title;
      filter();
      $("stories")
        .querySelectorAll("details")
        .forEach((d) => (d.open = true));
    }
    window.addEventListener("hashchange", (e) => {
      if (e.oldURL.endsWith("#news/social-financing")) $("clear").click();
      if (location.hash === "#news/social-financing") openReport();
    });
    openReport();
  }
  load().catch((e) => {
    $("lead").textContent =
      $("highlights").textContent =
      $("newsStatus").textContent =
        "新闻加载失败 · " + e.message;
  });
})();
