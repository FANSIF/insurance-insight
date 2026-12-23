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
    const chosen = [],
      seen = new Set();
    for (const r of sorted) {
      if (!seen.has(category(r)) && chosen.length < 5) {
        chosen.push(r);
        seen.add(category(r));
      }
    }
    for (const r of sorted)
      if (chosen.length < 5 && !chosen.some((c) => c.topic === r.topic))
        chosen.push(r);
    for (const r of sorted)
      if (chosen.length < 5 && !chosen.includes(r)) chosen.push(r);
    $("highlights").replaceChildren(...chosen.map(story));
    if (!chosen.length)
      $("highlights").textContent = "近30天没有匹配的发布，请查看历史档案。";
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
          [r.title, r.source, r.brief, category(r)]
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
      limit = 10;
      filter();
    };
    $("clear").onclick = () => {
      for (const id of ["search", "months", "category"]) $(id).value = "";
      limit = 10;
      filter();
    };
    filter();
  }
  load().catch((e) => {
    $("highlights").textContent = $("newsStatus").textContent =
      "新闻加载失败 · " + e.message;
  });
})();
