/* Draws the page from the data block. Text always goes in with textContent, never as HTML. */
(() => {
  const { spec, rows, brand } = JSON.parse(document.getElementById("data").textContent);
  const M = Metrics;
  const root = document.documentElement;
  const $ = id => document.getElementById(id);
  const filters = spec.filters || [];
  const selected = {};
  const redraws = [];
  const charts = [];
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const EMPTY = "No data for this selection";
  const LIMIT = 500;

  function el(tag, attributes = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, val] of Object.entries(attributes)) {
      if (key === "class") node.className = val;
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), val);
      else if (val !== null && val !== undefined && val !== false) node.setAttribute(key, val === true ? "" : val);
    }
    node.append(...children.filter(c => c !== null && c !== undefined));
    return node;
  }

  /* ---------- labels ---------- */
  function label(raw) {
    if (raw === null || raw === undefined || raw === "") return "(blank)";
    const match = /^(\d{4})-(\d{2})(?:-(\d{2}))?$/.exec(raw);
    if (!match) return String(raw);
    const day = new Date(Date.UTC(+match[1], +match[2] - 1, +(match[3] || 1)));
    if (Number.isNaN(day.getTime()) || +match[2] > 12) return String(raw);
    return new Intl.DateTimeFormat(brand.locale, { timeZone: "UTC", year: "numeric", month: "short", day: match[3] ? "numeric" : undefined }).format(day);
  }
  const span = list => list.length > 1 ? `${label(list[0])} – ${label(list[list.length - 1])}` : label(list[0]);
  const show = (number, metric, compact) => M.format(number, metric, brand, compact);
  const moneyField = spec.currency_field;
  /* The symbol follows the data: the metric's own rows first, then the currency filter. */
  function metricOf(key) {
    const metric = spec.metrics[key];
    if (metric.format !== "currency" || metric.currency || metric.type === "fixed" || !moneyField) return metric;
    const own = metric.where ? M.applyFilters(rows, metric.where) : rows;
    const found = M.groups(moneyField in selected ? M.applyFilters(own, { [moneyField]: selected[moneyField] }) : own, moneyField);
    return found.length === 1 && /^[A-Z]{3}$/.test(found[0]) ? { ...metric, currency: found[0] } : metric;
  }
  const namesOf = block => block.metrics || [block.metric];

  /* ---------- rows for the current choices ---------- */
  const periodField = spec.period && spec.period.field;
  function view() {
    const others = { ...selected };
    if (periodField) delete others[periodField];
    const all = M.applyFilters(rows, others);
    const p = M.periods(spec, selected);
    const pick = list => all.filter(r => list.includes(r[periodField]));
    return { all, p, current: p ? pick(p.current) : all, previous: p ? pick(p.previous) : [] };
  }
  const over = (data, field, key) => data.filter(r => (r[field] ?? null) === key);

  /* ---------- KPI cards ---------- */
  function spark(metric, data) {
    if (!periodField || metric.type === "fixed") return null;
    const values = M.groups(data, periodField).map(k => M.value(metric, over(data, periodField, k))).filter(v => v !== null);
    if (values.length < 3) return null;
    const low = Math.min(...values), high = Math.max(...values);
    const path = values.map((v, i) => `${i ? "L" : "M"}${(i / (values.length - 1) * 100).toFixed(2)},${(high === low ? 14 : 26 - (v - low) / (high - low) * 24).toFixed(2)}`).join("");
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 100 28");
    svg.setAttribute("preserveAspectRatio", "none");
    svg.setAttribute("aria-hidden", "true");
    svg.classList.add("spark");
    const line = document.createElementNS("http://www.w3.org/2000/svg", "path");
    line.setAttribute("d", path);
    svg.append(line);
    return svg;
  }

  function kpis(block) {
    const box = el("div", { class: "kpis full" });
    /* Even rows, so no card is left on its own. */
    const count = namesOf(block).length;
    box.style.setProperty("--columns", count <= 5 ? count : [4, 3, 5].find(n => count % n === 0) || 4);
    box.style.setProperty("--fewer", count <= 3 ? count : [3, 2, 4].find(n => count % n !== 1) || 3);
    redraws.push(() => {
      const v = view();
      box.replaceChildren(...namesOf(block).map(key => {
        const metric = metricOf(key);
        const fixed = metric.type === "fixed";
        const now = M.value(metric, v.current);
        const before = fixed ? metric.previous : v.p && v.p.previous.length ? M.value(metric, v.previous) : null;
        const change = M.change(now, before, metric, brand.locale);
        const line = el("div", { class: "kpi-change" });
        if (fixed && Object.keys(selected).length) line.append("Not filtered");
        else if (change) {
          const arrow = { up: "▲ ", down: "▼ ", flat: "" }[change.direction];
          const versus = spec.period && spec.period.previous_label && !(periodField in selected) ? spec.period.previous_label
            : v.p && v.p.previous.length ? span(v.p.previous) : "previous period";
          line.append(el("b", { class: change.tone }, arrow + change.text), ` vs ${versus}`);
        }
        return el("div", { class: "kpi" }, el("div", { class: "kpi-label" }, metric.label),
          el("div", { class: "kpi-value", title: show(now, metric) }, show(now, metric, true)), line, spark(metric, v.all));
      }));
    });
    return box;
  }

  /* ---------- charts ---------- */
  const css = name => getComputedStyle(root).getPropertyValue(`--${name}`).trim();
  const series = i => css(`series-${i % 6 + 1}`);
  const quiet = () => root.dataset.theme === "dark" ? "#69707f" : "#b4bac5";

  /* What a chart shows, without how it looks: {names, sets: [{name, metric, values}], scope} */
  function shape(block) {
    const v = view();
    const names = namesOf(block), by = block.by, overTime = by === periodField;
    const metric = metricOf(names[0]);
    const data = overTime || !v.p ? v.all : v.current;
    const scope = overTime || !v.p ? null : spec.period.current_label && !(periodField in selected) ? spec.period.current_label : span(v.p.current);

    if (block.type === "compare" && names.length === 1) {
      const keys = overTime ? v.p.current : M.groups(v.current.concat(v.previous), by);
      const at = (list, set, key, i) => M.value(metric, overTime ? over(v.all, by, list[i]) : over(set, by, key));
      return {
        scope, keys, metric, sets: [
          { name: spec.period.current_label || span(v.p.current), metric, values: keys.map((k, i) => at(v.p.current, v.current, k, i)) },
          { name: spec.period.previous_label || (v.p.previous.length ? span(v.p.previous) : "Previous"), metric, quiet: true, values: keys.map((k, i) => overTime && v.p.previous[i] === undefined ? null : at(v.p.previous, v.previous, k, i)) }]
      };
    }
    let keys = M.groups(data, by);
    if (block.split) {
      /* The biggest groups over all data keep their place and colour whatever is filtered. */
      const size = k => Math.abs(M.value(metric, over(rows, block.split, k)) || 0);
      let parts = M.groups(rows, block.split);
      if (parts.length > 6) parts = [...parts].sort((a, b) => size(b) - size(a)).slice(0, 5);
      const rest = M.groups(rows, block.split).length > parts.length;
      const cell = (k, test) => M.value(metric, over(data, by, k).filter(r => test(r[block.split] ?? null)));
      const sets = parts.map(p => ({ name: label(p), metric, values: keys.map(k => cell(k, x => x === p)) }));
      if (rest) sets.push({ name: parts.includes("Other") ? "All others" : "Other", metric, quiet: true, values: keys.map(k => cell(k, x => !parts.includes(x))) });
      return { scope, keys, metric, sets };
    }
    if (block.type === "bar" && !overTime) {
      const value = new Map(keys.map(k => [k, M.value(metric, over(data, by, k))]));
      keys = keys.sort((a, b) => (value.get(b) ?? -Infinity) - (value.get(a) ?? -Infinity));
      const top = block.top || 15;
      let values = keys.map(k => value.get(k));
      let folded = null;
      if (keys.length > top) {
        const tail = new Set(keys.slice(top));
        folded = `Other (${tail.size})`;
        values = values.slice(0, top).concat(M.value(metric, data.filter(r => tail.has(r[by] ?? null))));
        keys = keys.slice(0, top);
      }
      return { scope, keys, folded, metric, sets: [{ name: metric.label, metric, values }] };
    }
    return { scope, keys, metric, sets: names.map((n, i) => ({ name: metricOf(n).label, metric: metricOf(n), quiet: block.type === "compare" && i === 1, values: keys.map(k => M.value(metricOf(n), over(data, by, k))) })) };
  }

  function look(block, s, labels) {
    const text = css("text"), muted = css("muted"), card = css("card"), font = getComputedStyle(document.body).fontFamily;
    const flat = block.type === "bar" && block.by !== periodField;
    const many = s.sets.length > 1;
    const inkOf = (set, i) => set.quiet ? quiet() : series(i);
    const category = {
      type: "category", data: labels, inverse: flat, boundaryGap: block.type !== "line",
      axisTick: { show: false }, axisLine: { lineStyle: { color: css("line") } },
      axisLabel: { color: muted, fontFamily: font, fontSize: 12, hideOverlap: true, ...(flat ? { width: 130, overflow: "truncate" } : {}) }
    };
    const numeric = {
      type: "value", splitNumber: 4, splitLine: { lineStyle: { color: css("grid") } },
      axisLabel: { color: muted, fontFamily: font, fontSize: 12, hideOverlap: true, formatter: v => s.metric.format === "percent" ? new Intl.NumberFormat(brand.locale, { style: "percent", maximumFractionDigits: 1 }).format(v) : show(v, s.metric, true) }
    };
    const tag = { color: text, fontFamily: font, fontSize: 12, formatter: p => show(p.value, s.metric, true) };
    return {
      animation: !still, animationDuration: 500, animationDurationUpdate: 250, textStyle: { fontFamily: font },
      grid: { left: 4, right: flat ? 64 : block.type === "line" ? 76 : 12, top: many ? 40 : 20, bottom: 4, containLabel: true },
      legend: { show: many, type: "scroll", top: 0, left: 0, itemWidth: 12, itemHeight: 8, icon: "roundRect", textStyle: { color: text, fontFamily: font, fontSize: 12 }, pageTextStyle: { color: muted }, pageIconColor: text },
      tooltip: {
        trigger: "axis", renderMode: "richText", confine: true, axisPointer: { type: block.type === "line" ? "line" : "shadow", lineStyle: { color: muted }, shadowStyle: { color: "rgba(128,128,128,.12)" } },
        backgroundColor: card, borderColor: css("line"), borderWidth: 1, textStyle: { color: text, fontFamily: font, fontSize: 13 },
        formatter: list => [labels[list[0].dataIndex], ...list.map(p => `${p.seriesName}: ${show(p.value, s.metric)}`)].join("\n")
      },
      xAxis: flat ? numeric : category, yAxis: flat ? category : numeric,
      series: s.sets.map((set, i) => {
        const base = { name: set.name, data: set.values, itemStyle: { color: inkOf(set, i) } };
        if (block.type === "line") return {
          ...base, type: "line", symbol: "circle", symbolSize: 8, showSymbol: labels.length <= 24, showAllSymbol: true, connectNulls: false,
          lineStyle: { width: 2, type: i >= 6 ? "dashed" : "solid" }, itemStyle: { color: inkOf(set, i), borderColor: card, borderWidth: 1 },
          endLabel: { show: !many, ...tag }, emphasis: { focus: many ? "series" : "none" }
        };
        const stack = block.type === "stacked";
        return {
          ...base, type: "bar", barMaxWidth: stack ? 36 : 24, barGap: "10%", stack: stack ? "all" : undefined,
          itemStyle: { color: inkOf(set, i), borderRadius: stack ? 0 : flat ? [0, 4, 4, 0] : [4, 4, 0, 0], ...(stack ? { borderColor: card, borderWidth: 1 } : {}) },
          label: { show: flat || !many && labels.length <= 8, position: flat ? "right" : "top", ...tag }
        };
      })
    };
  }

  function custom(block) {
    const font = getComputedStyle(document.body).fontFamily, ink = { color: css("text"), fontFamily: font };
    const axis = { axisLine: { lineStyle: { color: css("line") } }, axisLabel: { color: css("muted"), fontFamily: font }, splitLine: { lineStyle: { color: css("grid") } } };
    const own = block.option;
    const merge = (base, extra) => Array.isArray(extra) ? extra.map(e => merge(base, e)) : { ...base, ...extra };
    const option = {
      color: [0, 1, 2, 3, 4, 5].map(series), animation: !still, ...own, textStyle: { ...ink, ...own.textStyle },
      tooltip: { trigger: "item", confine: true, backgroundColor: css("card"), borderColor: css("line"), textStyle: ink, ...own.tooltip, renderMode: "richText" }
    };
    if (own.legend) option.legend = merge({ textStyle: ink }, own.legend);
    for (const name of ["xAxis", "yAxis"]) if (own[name]) option[name] = merge(axis, own[name]);
    option.series = [].concat(own.series || []).map(s => ({ ...s, label: { ...ink, ...s.label } }));
    return option;
  }

  function dataTable(s, labels, first) {
    return el("table", {}, el("thead", {}, el("tr", {}, el("th", { scope: "col" }, first), ...s.sets.map(x => el("th", { class: "number", scope: "col" }, x.name)))),
      el("tbody", {}, ...labels.map((name, i) => el("tr", {}, el("td", {}, name), ...s.sets.map(x => el("td", { class: "number" }, show(x.values[i], x.metric)))))));
  }

  function chart(block) {
    const isCustom = block.type === "custom";
    const scope = el("p", { class: "scope" });
    const plot = el("div", { class: "chart", role: "img" });
    const empty = el("p", { class: "empty", hidden: true }, EMPTY);
    const more = el("div", { class: "scroll" });
    const card = el("figure", { class: `card ${block.width === "full" ? "full" : ""}` }, el("h3", {}, block.title), scope, plot, empty,
      isCustom ? null : el("details", {}, el("summary", {}, "Show data"), more));
    let instance;
    const fail = problem => {
      console.error(block.title, problem);
      if (instance) { instance.dispose(); instance = null; }
      plot.hidden = true;
      empty.hidden = false;
      empty.textContent = "This chart could not be drawn. Check its settings.";
    };
    const draw = () => {
      if (isCustom) {
        scope.textContent = [block.note, Object.keys(selected).length ? "Not filtered" : null].filter(Boolean).join(" · ");
        plot.setAttribute("aria-label", [block.title, block.note].filter(Boolean).join(". "));
        instance ||= echarts.init(plot, null, { renderer: "svg" });
        instance.setOption(custom(block), true);
        return;
      }
      const s = shape(block);
      const labels = s.keys.map(label).concat(s.folded || []);
      scope.textContent = [s.scope, block.note].filter(Boolean).join(" · ");
      const nothing = !s.sets.some(x => x.values.some(v => v !== null));
      plot.hidden = nothing;
      empty.hidden = !nothing;
      if (nothing) { more.replaceChildren(); return; }
      const flat = block.type === "bar" && block.by !== periodField;
      plot.style.height = flat ? `${Math.max(block.width === "full" ? 140 : 300, labels.length * 34 + 48)}px` : "";
      const facts = labels.slice(0, 20).map((name, i) => `${name}: ${s.sets.map(x => (s.sets.length > 1 ? x.name + " " : "") + show(x.values[i], x.metric, true)).join(", ")}`);
      plot.setAttribute("aria-label", `${block.title}. ${facts.join("; ")}${labels.length > 20 ? "; and more in the data table" : ""}`);
      more.replaceChildren(dataTable(s, labels, heading(block.by)));
      instance ||= echarts.init(plot, null, { renderer: "svg" });
      instance.resize();
      instance.setOption(look(block, s, labels), true);
    };
    redraws.push(() => { try { draw(); } catch (problem) { fail(problem); } });
    charts.push(() => instance && !plot.hidden && instance.resize());
    new ResizeObserver(() => instance && !plot.hidden && instance.resize()).observe(card);
    return card;
  }

  /* ---------- tables ---------- */
  function heading(field) {
    const named = filters.find(f => f.field === field);
    if (named && named.label) return named.label;
    const words = String(field).replace(/_/g, " ");
    return words.charAt(0).toUpperCase() + words.slice(1);
  }

  function table(block) {
    const names = namesOf(block);
    const scope = el("p", { class: "scope" });
    const box = el("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": block.title });
    const card = el("div", { class: `card ${block.width === "half" ? "" : "full"}` }, el("h3", {}, block.title), scope, box);
    let sort = null, focus = null;
    const draw = () => {
      const v = view();
      const data = block.by.includes(periodField) ? v.p && periodField in selected ? v.current : v.all : v.current;
      const group = list => {
        const found = new Map();
        for (const row of list) {
          const key = JSON.stringify(block.by.map(f => row[f] ?? null));
          found.has(key) ? found.get(key).push(row) : found.set(key, [row]);
        }
        return found;
      };
      const before = block.change ? group(v.previous) : new Map();
      /* One cell per metric, plus one for its change if asked for: {sort, text, tone} */
      const cells = (own, old) => names.flatMap(n => {
        const metric = metricOf(n), now = M.value(metric, own);
        const cell = { sort: now, text: show(now, metric) };
        if (!block.change) return [cell];
        const c = M.change(now, M.value(metric, old || []), metric, brand.locale);
        return [cell, c ? { sort: c.amount, text: { up: "▲ ", down: "▼ ", flat: "" }[c.direction] + c.text, tone: c.tone } : { sort: null, text: "–" }];
      });
      const draws = list => list.map(c => el("td", { class: `number ${c.tone || ""}` }, c.text));
      const lines = [...group(data)].map(([key, own]) => ({ keys: JSON.parse(key), values: cells(own, before.get(key)) }));
      if (sort) {
        const at = l => sort.column < block.by.length ? l.keys[sort.column] : l.values[sort.column - block.by.length].sort;
        lines.sort((a, b) => {
          const x = at(a), y = at(b);
          if (x === null || y === null) return (x === null) - (y === null);
          return sort.way * (typeof x === "number" && typeof y === "number" ? x - y : String(x).localeCompare(String(y), brand.locale, { numeric: true }));
        });
      }
      scope.textContent = [v.p && !block.by.includes(periodField) ? spec.period.current_label && !(periodField in selected) ? spec.period.current_label : span(v.p.current) : null, block.note,
        lines.length > LIMIT ? `First ${LIMIT} of ${lines.length} rows` : null].filter(Boolean).join(" · ");
      if (!lines.length) { box.replaceChildren(el("p", { class: "empty" }, EMPTY)); return; }
      const titles = block.by.map(heading).concat(names.flatMap(n => block.change ? [metricOf(n).label, "Change"] : [metricOf(n).label]));
      const head = titles.map((title, i) => {
        const active = sort && sort.column === i;
        const button = el("button", {
          type: "button", onclick: () => {
            const isNumber = i >= block.by.length;
            sort = { column: i, way: active ? -sort.way : isNumber ? -1 : 1 };
            focus = i;
            draw();
          }
        }, title + (active ? sort.way > 0 ? " ↑" : " ↓" : ""));
        return el("th", { scope: "col", class: i >= block.by.length ? "number" : "", "aria-sort": active ? sort.way > 0 ? "ascending" : "descending" : null }, button);
      });
      box.replaceChildren(el("table", { class: "detail" }, el("thead", {}, el("tr", {}, ...head)),
        el("tbody", {}, ...lines.slice(0, LIMIT).map(l => el("tr", {}, ...l.keys.map(k => el("td", {}, label(k))), ...draws(l.values)))),
        lines.length > 1 ? el("tfoot", {}, el("tr", {}, el("td", { colspan: block.by.length }, "Total"), ...draws(cells(data, v.previous)))) : null));
      if (focus !== null) { box.querySelectorAll("th button")[focus].focus(); focus = null; }
    };
    redraws.push(draw);
    return card;
  }

  /* ---------- page ---------- */
  const redraw = () => {
    const chosen = filters.filter(f => f.field in selected).map(f => `${f.label || heading(f.field)}: ${label(selected[f.field])}`);
    $("active").textContent = chosen.length ? `Filtered by ${chosen.join(", ")}` : "";
    redraws.forEach(draw => draw());
  };

  function buildFilters() {
    if (!filters.length) return;
    const form = $("filters");
    const start = () => filters.forEach(f => { delete selected[f.field]; if (f.default !== undefined && f.default !== null) selected[f.field] = f.default; });
    const boxes = filters.map(f => {
      const options = f.field === periodField ? spec.period.current : M.groups(rows, f.field);
      const box = el("select", {
        onchange: () => {
          if (box.value === "") delete selected[f.field]; else selected[f.field] = options[+box.value];
          reset.hidden = !changed();
          redraw();
        }
      }, f.all === false ? null : el("option", { value: "" }, "All"), ...options.map((o, i) => el("option", { value: i }, label(o))));
      const sync = () => { box.value = f.field in selected ? String(options.indexOf(selected[f.field])) : ""; };
      return { f, box, sync };
    });
    const changed = () => filters.some(f => (selected[f.field] ?? null) !== (f.default ?? null));
    const reset = el("button", { type: "button", hidden: true, onclick: () => { start(); boxes.forEach(b => b.sync()); reset.hidden = true; redraw(); } }, "Reset");
    start();
    boxes.forEach(b => b.sync());
    form.append(...boxes.map(b => el("label", {}, b.f.label || heading(b.f.field), b.box)), reset);
    form.addEventListener("submit", e => e.preventDefault());
    form.hidden = false;
  }

  function buildTheme() {
    const button = $("theme"), system = matchMedia("(prefers-color-scheme: dark)");
    let chosen = brand.theme === "auto" ? null : brand.theme;
    let viewer = root.dataset.theme, shown;  // An artifact viewer may set the theme on the page, at any time.
    const apply = () => {
      root.dataset.theme = shown = chosen || viewer || (system.matches ? "dark" : "light");
      button.textContent = root.dataset.theme === "dark" ? "Light mode" : "Dark mode";
    };
    apply();
    button.hidden = brand.theme !== "auto";
    button.addEventListener("click", () => { chosen = root.dataset.theme === "dark" ? "light" : "dark"; apply(); redraw(); });
    system.addEventListener("change", () => { if (!chosen) { apply(); redraw(); } });
    new MutationObserver(() => {
      if (root.dataset.theme === shown) return;
      viewer = root.dataset.theme;
      if (brand.theme === "auto") chosen = null;
      apply();
      redraw();
    }).observe(root, { attributes: true, attributeFilter: ["data-theme"] });
    let before;
    addEventListener("beforeprint", () => { before = shown; root.dataset.theme = shown = "light"; redraw(); charts.forEach(fit => fit()); });
    addEventListener("afterprint", () => { root.dataset.theme = shown = before; redraw(); });
  }

  function buildText() {
    $("subtitle").textContent = spec.subtitle || "";
    $("origin").append(el("dt", {}, "Data as of"), el("dd", {}, label(spec.as_of)), el("dt", {}, "Source"), el("dd", {}, spec.source));
    if (spec.sample_data) { $("sample").textContent = "Sample data: all numbers are made up."; $("sample").hidden = false; }
    const used = [...new Set(spec.sections.flatMap(s => s.blocks).filter(b => b.type !== "custom").flatMap(namesOf))].map(metricOf).filter(m => m.definition);
    if (used.length) $("footer").append(el("dl", {}, ...used.flatMap(m => [el("dt", {}, m.label), el("dd", {}, m.definition)])));
    $("footer").append(el("p", {}, `${brand.company} · ${spec.source} · Data as of ${label(spec.as_of)}`));
  }

  buildTheme();
  buildText();
  buildFilters();
  for (const section of spec.sections) {
    const draw = b => b.type === "kpis" ? kpis(b) : b.type === "table" ? table(b) : chart(b);
    $("main").append(el("section", {}, section.heading ? el("h2", {}, section.heading) : null, section.note ? el("p", { class: "note" }, section.note) : null,
      el("div", { class: "blocks" }, ...section.blocks.map(draw))));
  }
  redraw();
  document.fonts.ready.then(() => { if (document.fonts.size) redraw(); });
})();
