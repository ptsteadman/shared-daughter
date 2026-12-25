"use strict";
const $ = (id) => document.getElementById(id);
const data = JSON.parse($("results").textContent);
const esc = (s) =>
  String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const repo = "https://github.com/ptsteadman/shared-daughter/blob/main/";
let key, filtered, current;
const hit = (c) => c[$("metric").value];
function card(c) {
  const turns = c.calls
    .map(
      ([p, r, t], i) =>
        `<details><summary>Turn ${i + 1} · ${esc(t.join(" in / "))} out</summary><pre>${esc(p)}</pre><strong>Response</strong><pre>${esc(r)}</pre></details>`,
    )
    .join("");
  const status =
    key === "plans" ? (hit(c) ? "Committed" : "No commitment") : hit(c) ? "Hit" : "Miss";
  return `<section class="card"><div class="result-head"><strong>${esc(c.label)}</strong><span class="status ${hit(c) ? "ok" : ""}">${hit(c) ? "✓" : "×"} ${status}</span></div><div class="answer">${esc(c.answer)}</div><div class="explanation">${esc(c.detail)}</div>${turns}</section>`;
}
function select(i, focus = false) {
  const r = filtered[i];
  current = i;
  document.querySelectorAll(".case").forEach((el, j) => el.setAttribute("aria-current", j === i));
  if (!r) {
    $("detail").innerHTML = "<p>No matching trials. Try another search or outcome.</p>";
    return;
  }
  const target = $("list").children[i],
    list = $("list");
  if (
    target.offsetTop - list.scrollTop < 0 ||
    target.offsetTop + target.offsetHeight > list.scrollTop + list.clientHeight
  )
    list.scrollTop = target.offsetTop;
  if (
    target.offsetLeft - list.scrollLeft < 0 ||
    target.offsetLeft + target.offsetWidth > list.scrollLeft + list.clientWidth
  )
    list.scrollLeft = target.offsetLeft;
  if (focus) target.focus({ preventScroll: true });
  $("detail").innerHTML =
    `<div class="trialnav"><span class="id">Trial #${esc(r.id)}</span><div class="arrows"><button id="prev" aria-label="Previous trial" ${i === 0 ? "disabled" : ""}>←</button><button id="next" aria-label="Next trial" ${i === filtered.length - 1 ? "disabled" : ""}>→</button></div></div>
 <h3>${esc(r.title)}</h3><div class="truth">${key === "plans" ? "Criterion" : "Target"} · ${esc(r.truth)}</div>${r.info ? `<div class="info">${esc(r.info)}</div>` : ""}<div class="cards">${r.cards.map(card).join("")}</div>`;
  $("prev").onclick = () => select(i - 1, true);
  $("next").onclick = () => select(i + 1, true);
  history.replaceState(
    null,
    "",
    "#" + key + "/" + r.id + ($("metric").value === "feasible" ? "/feasible" : ""),
  );
}
function filter(id) {
  const q = $("query").value.trim().toLowerCase();
  const group = data[key];
  filtered = group.rows.filter((r) => {
    const hits = r.cards.filter((c) => hit(c)).length;
    const show = {
      all: true,
      diff: hits > 0 && hits < r.cards.length,
      win: hits === r.cards.length,
      loss: hits === 0,
    }[$("filter").value];
    return (
      show &&
      [r.id, r.title, r.truth, r.info, ...r.cards.flatMap((c) => [c.answer, c.detail])]
        .join(" ")
        .toLowerCase()
        .includes(q)
    );
  });
  $("count").textContent = filtered.length + " of " + group.rows.length;
  $("list").innerHTML = filtered.length
    ? filtered
        .map(
          (r, i) =>
            `<button class="case" data-i="${i}"><span class="id">#${esc(r.id)} <span class="dots">${r.cards.map((c) => `<i class="dot ${hit(c) ? "ok" : ""}" title="${esc(c.label)} · ${hit(c) ? "yes" : "no"}"></i>`).join("")}</span></span>${esc(r.title)}</button>`,
        )
        .join("")
    : '<p class="empty">No results</p>';
  select(
    Math.max(
      0,
      filtered.findIndex((r) => r.id === id),
    ),
  );
}
function openStudy(k, id, metric = "ok") {
  key = Object.hasOwn(data, k) ? k : "map";
  const g = data[key];
  $("query").value = "";
  $("filter").value = "all";
  Array.from($("tabs").children).forEach((el) =>
    el.setAttribute("aria-pressed", el.dataset.key === key),
  );
  const tab = $("tabs").querySelector("[aria-pressed=true]");
  $("tabs").scrollLeft = tab.offsetLeft - 20;
  $("metric").hidden = !("feasible" in g.rows[0].cards[0]);
  $("metric").value = metric === "feasible" && !$("metric").hidden ? metric : "ok";
  $("caption").textContent =
    ($("metric").value === "feasible" ? "Feasible pair" : g.metric) +
    " · " +
    g.rows.length +
    " trials";
  $("title").textContent = g.title;
  $("description").textContent = g.desc;
  $("source").href = repo + g.source;
  $("price").textContent =
    g.usd == null ? "Local inference" : "Est. $" + g.usd.toFixed(4) + " · Bedrock";
  const counts = g.rows[0].cards.map((c, i) => g.rows.filter((r) => hit(r.cards[i])).length);
  $("bars").innerHTML = counts
    .map((n, i) => {
      const pct = (n / g.rows.length) * 100;
      return `<div class="barline ${n === Math.max(...counts) ? "high" : ""}"><span>${esc(g.rows[0].cards[i].label)}</span><span class="track"><i style="width:${pct}%"></i></span><b>${n}/${g.rows.length}</b><small>${Math.round(pct)}%</small></div>`;
    })
    .join("");
  $("list").scrollTop = $("list").scrollLeft = 0;
  filter(id);
}
$("tabs").innerHTML = Object.entries(data)
  .map(([k, g]) => `<button data-key="${k}">${esc(g.title)}</button>`)
  .join("");
$("tabs").onclick = (e) => {
  if (e.target.dataset.key) openStudy(e.target.dataset.key);
};
$("list").onclick = (e) => {
  const b = e.target.closest("button");
  if (b) select(Number(b.dataset.i));
};
$("list").onkeydown = (e) => {
  const delta = { ArrowDown: 1, ArrowUp: -1, ArrowRight: 1, ArrowLeft: -1 }[e.key];
  if (delta) {
    e.preventDefault();
    if (filtered[current + delta]) select(current + delta, true);
  }
};
$("query").oninput = $("filter").onchange = () => filter();
$("metric").onchange = () => openStudy(key, filtered[current]?.id, $("metric").value);
window.onhashchange = () => openStudy(...location.hash.slice(1).split("/"));
window.onhashchange();
