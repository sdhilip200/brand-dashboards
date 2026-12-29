/* Calculations and number formats. No page access, so this also runs in Node for tests. */
const Metrics = (() => {
  const isNumber = v => typeof v === "number" && Number.isFinite(v);

  const applyFilters = (rows, selected) =>
    rows.filter(row => Object.entries(selected).every(([field, wanted]) => [].concat(wanted).includes(row[field] ?? null)));

  function add(rows, field) {
    const found = rows.map(r => r[field]).filter(isNumber);
    return found.length ? found.reduce((a, b) => a + b, 0) : null;
  }

  /* Must agree with total() in scripts/check.py. */
  function value(metric, rows) {
    if (metric.type === "fixed") return metric.value ?? null;
    const own = metric.where ? applyFilters(rows, metric.where) : rows;
    if (metric.type === "sum") return add(own, metric.field);
    const top = add(own, metric.num), bottom = add(own, metric.den);
    return top === null || !bottom ? null : top / bottom;
  }

  function change(current, previous, metric, locale) {
    if (!isNumber(current) || !isNumber(previous)) return null;
    const points = metric.format === "percent";
    if (!points && previous === 0) return null;
    const amount = points ? (current - previous) * 100 : (current - previous) / Math.abs(previous) * 100;
    const rounded = Math.round(amount * 10) / 10;
    const text = new Intl.NumberFormat(locale, { minimumFractionDigits: 1, maximumFractionDigits: 1, signDisplay: "exceptZero" })
      .format(rounded || 0) + (points ? " pp" : "%");
    const direction = rounded > 0 ? "up" : rounded < 0 ? "down" : "flat";
    const good = metric.good || "neutral";
    const tone = direction === "flat" || good === "neutral" ? "neutral" : direction === good ? "good" : "bad";
    return { text, direction, tone, amount: rounded || 0 };
  }

  /* Lakh and crore suit rupees and taka, not dollars or euros shown to the same reader. */
  const LAKH = ["INR", "PKR", "BDT", "NPR", "LKR"];
  const localeFor = (metric, brand) =>
    metric.format === "currency" && /-IN\b/.test(brand.locale) && !LAKH.includes(metric.currency || brand.currency) ? "en-US" : brand.locale;

  function format(number, metric, brand, compact) {
    if (!isNumber(number)) return "–";
    const options = {};
    if (metric.format === "currency") Object.assign(options, { style: "currency", currency: metric.currency || brand.currency, trailingZeroDisplay: "stripIfInteger" });
    if (metric.format === "percent") Object.assign(options, { style: "percent", minimumFractionDigits: 1, maximumFractionDigits: 1 });
    if (metric.format === "number") options.maximumFractionDigits = 2;
    if (compact && metric.format !== "percent" && Math.abs(number) >= 10000)
      Object.assign(options, { notation: "compact", minimumFractionDigits: 0, maximumFractionDigits: 2 });
    else if (isNumber(metric.decimals))
      Object.assign(options, { minimumFractionDigits: metric.decimals, maximumFractionDigits: metric.decimals, trailingZeroDisplay: "auto" });
    return new Intl.NumberFormat(localeFor(metric, brand), options).format(number);
  }

  /* Dates and numbers in order; anything else (such as Jan, Feb) as it comes in the data. */
  function groups(rows, field) {
    const all = [...new Set(rows.map(r => r[field] ?? null))];
    const found = all.filter(v => v !== null);
    if (found.every(isNumber)) found.sort((a, b) => a - b);
    else if (found.every(v => /^\d{4}(-|$)/.test(v))) found.sort();
    return all.length > found.length ? [...found, null] : found;
  }

  function periods(spec, selected) {
    if (!spec.period) return null;
    const { field, current } = spec.period, previous = spec.period.previous || [];
    if (!(field in selected)) return { current, previous };
    const match = previous[current.indexOf(selected[field])];
    return { current: [selected[field]], previous: match === undefined ? [] : [match] };
  }

  return { applyFilters, value, change, format, groups, periods };
})();
if (typeof module !== "undefined") module.exports = Metrics;
