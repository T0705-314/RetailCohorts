"use strict";
const $ = id => document.getElementById(id);
const n = x => x.toLocaleString("zh-CN");
const pct = x => x == null ? "—" : x.toFixed(2) + "%";
const kpi = (title, value, note) => "<div><span>" + title + "</span><b>" + value + "</b><small>" + note + "</small></div>";
const bar = (val, kind) => '<div class="track ' + (val == null ? 'empty' : '') + '"><i class="' + kind + '" style="width:' + (val || 0) + '%"></i></div>';
let horizon = 90;

function render() {
  const group = data.cohorts.filter(r => r.segment === $("market").value);
  const total = group.find(r => r.period === "total" && r.horizon === horizon);
  const months = group.filter(r => r.period !== "total" && r.horizon === horizon);
  const gap = 100 * (total.hits / total.eligible - total.observed_hits / total.buyers);
  const delta = (gap >= 0 ? "+" : "−") + Math.abs(gap).toFixed(2);
  const missing = total.buyers - total.eligible;
  $("summary").innerHTML = [
    kpi("满 " + horizon + " 天的顾客复购率", pct(total.mature_pct), n(total.hits) + " 人复购 / " + n(total.eligible) + " 人满期"),
    kpi("全部顾客复购率", pct(total.observed_pct), n(total.observed_hits) + " 人复购 / " + n(total.buyers) + " 人"),
    kpi("两种口径相差", delta + '<em> 个百分点</em>', n(missing) + " 人观察期未满")
  ].join("");
  $("context").textContent = "首购后第 1 到第 " + horizon + " 天再次购买即计入。右侧依次是满期复购率和满期人数。";
  $("chart").innerHTML = months.map(r => {
    const partial = r.eligible > 0 && r.eligible < r.buyers;
    return '<div class="month"><span>' + r.period + (partial ? "*" : "") +
      '</span><div class="pair">' + bar(r.mature_pct, "full") + bar(r.observed_pct, "all") +
      '</div><strong>' + pct(r.mature_pct) + '</strong><span class="count">' + n(r.eligible) + ' 人</span></div>';
  }).join("");
  $("audit").innerHTML = months.map(r =>
    "<tr><td>" + r.period + "</td><td>" + n(r.buyers) + "</td><td>" + n(r.observed_hits) +
    "</td><td>" + n(r.eligible) + "</td><td>" + (r.hits ?? "—") + '</td><td class="mark">' + pct(r.mature_pct) + "</td></tr>"
  ).join("");
  $("takeaway").innerHTML = "<strong>这 " + Math.abs(gap).toFixed(2) + " 个百分点怎么来的？</strong> " +
    n(missing) + " 人尚未满 " + horizon + " 天，其中 " + n(total.observed_hits - total.hits) +
    " 人已经复购。计算满期指标时，需要把这一组同时移出分子和分母。差值以未四舍五入的比例计算。两组顾客的构成也随之改变，不能解读为运营带来的提升。";
  const panel = group.filter(r => r.period === "total");
  $("panelText").textContent = "固定跟踪满 90 天的 " + n(total.panel) + " 人，避免随时间窗口切换样本。每个区间仅计入首次复购。";
  $("panel").innerHTML = panel.map((r, i) =>
    '<div class="slice"><span>' + (i*30+1) + '–' + r.horizon + ' 天</span><b>' +
    n(r.panel_hits - (i > 0 ? panel[i-1].panel_hits : 0)) + ' 人</b><small>累计 ' + pct(r.panel_pct) + '</small></div>'
  ).join("");
  $("action").textContent = "运营建议　按相同观察期比较各批顾客。若要验证提前提醒能否促成复购，可将第 30 天尚未复购的顾客随机分组，比较第 60 天的累计复购率。";
}

const steps = {incomplete_day:"剔除最后一个不完整交易日", cancellation:"剔除取消单", non_positive:"剔除非正单价或数量", unknown_customer:"剔除无顾客编号的记录", non_standard_sku:"剔除不符合规则的商品码", kept:"保留有效商品行"};
const g = data.grain[0];
$("grain").textContent = "逐行按顺序匹配，每行只归入一类。" + n(g.raw_lines) + " 行交易 → " + n(g.kept_lines) + " 行有效商品 → " + n(g.invoices) + " 张发票 → " + n(g.purchase_days) + " 个顾客购买日 → " + n(g.buyers) + " 位顾客。";
$("cleaning").innerHTML = Object.entries(steps).map(([key, label]) => {
  const count = data.line_audit.find(r => r.reason === key).line_count;
  return "<tr><td>" + label + "</td><td>" + n(count) + "</td><td>" + pct(100 * count / g.raw_lines) + "</td></tr>";
}).join("");
document.querySelectorAll("[data-h]").forEach(button => button.addEventListener("click", () => {
  horizon = Number(button.dataset.h);
  document.querySelectorAll("[data-h]").forEach(b => b.setAttribute("aria-pressed", String(b === button)));
  render();
}));
$("market").addEventListener("change", render);
render();
