"use strict";
const $ = (id) => document.getElementById(id);
const data = JSON.parse($("results").textContent);
const extras = data._extra;
delete data._extra;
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
  const labels =
    key === "plans"
      ? ["Scout 1 proposal", "Scout 2 proposal", "Coordinator decision"]
      : key === "codes"
        ? ["Sender", "Reader"]
        : ["paths", "jobs"].includes(key)
          ? [
              ...(c.calls.length !== 2 ? ["Recipe choice"] : []),
              ...(c.label.includes("lead") ? ["Worker", "Lead"] : ["Bidder 1", "Bidder 2"]),
            ]
          : c.calls.length === 1
            ? ["Navigator"]
            : ["Scout 1", "Scout 2", "Navigator"];
  const turns = c.calls
    .map(
      ([p, r, t], i) =>
        `<details><summary>${labels[i]} · View prompt and reply</summary><p>${esc(t.join(" input / "))} output tokens</p><pre>${esc(p)}</pre><strong>Response</strong><pre>${esc(r)}</pre></details>`,
    )
    .join("");
  const lines =
    key === "plans"
      ? c.calls
          .map(
            ([, response], i) =>
              `<div class="quote"><b>${labels[i]}</b><p>${esc(response)}</p></div>`,
          )
          .join("")
      : "";
  const status =
    key === "plans" ? (hit(c) ? "Committed" : "No commitment") : hit(c) ? "Hit" : "Miss";
  return `<section class="card"><div class="result-head"><strong>${esc(c.label)}</strong><span class="status ${hit(c) ? "ok" : ""}">${hit(c) ? "✓" : "×"} ${status}</span></div><div class="answer">${esc(c.answer)}</div><div class="explanation">${esc(c.detail)}</div>${lines}${turns}</section>`;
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
 <h3>${esc(r.title)}</h3><div class="truth">${key === "plans" ? "Criterion" : r.paths || r.split ? "One optimum" : "Target"} · ${esc(r.truth)}</div>${illustrate(r)}${r.info ? `<div class="info">${esc(r.info)}</div>` : ""}<div class="cards">${r.cards.map(card).join("")}</div>`;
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
  $("guide").innerHTML = guide[key];
  if (key === "plans" || key === "prep") {
    const button = document.createElement("button");
    button.textContent = "Inspect fresh Bedrock reasoning replays →";
    button.className = "replay";
    button.onclick = showReplays;
    $("guide").append(button);
  }
  $("legend").textContent =
    (key === "plans" ? "Green dots mark qualifying plans." : "Green dots mark hits.") +
    " Dots follow chart order. Filters change the trial list only.";
  $("source").href = repo + g.source;
  $("price").textContent =
    g.usd == null ? "Local inference" : "Est. $" + g.usd.toFixed(4) + " · Bedrock";
  const counts = g.rows[0].cards.map((c, i) => g.rows.filter((r) => hit(r.cards[i])).length);
  const explain = [
    "Each scout picks one private fact without help.",
    "Scouts can accept or ignore a trained model’s top pick.",
    "The two top picks go directly to the navigator.",
    "Send the first fact mentioning the start or destination.",
    "The navigator sees all five facts, including three distractors.",
  ];
  $("bars").innerHTML =
    (key === "map" ? "<strong>Both directions correct · same 96 maps</strong>" : "") +
    counts
      .map((n, i) => {
        const pct = (n / g.rows.length) * 100;
        return `<div class="barline ${n === Math.max(...counts) ? "high" : ""}"><span>${esc(g.rows[0].cards[i].label)}</span><span class="track"><i style="width:${pct}%"></i></span><b>${n}/${g.rows.length}</b><small>${Math.round(pct)}%</small></div>${key === "map" ? `<p class="barhelp">${explain[i]}</p>` : ""}`;
      })
      .join("");
  $("list").scrollTop = $("list").scrollLeft = 0;
  filter(id ?? (key === "map" ? "836" : undefined));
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

const guide = {
  map: '<b>Qwen3 Next · bAbI Task 19 adaptation</b> &nbsp; Two scouts see different facts → each sends one → a navigator gives two compass directions. A small Transformer trained on 11,978 practice views recommends one fact per scout. “Automatic” forwards those facts directly. The endpoint rule takes the first fact mentioning either end. Advice changed 19 wrong answers to correct and lost six. <a href="#map/347">See a case where the messages stayed the same.</a>',
  plans:
    "<b>How did the teams decide?</b> Two Qwen scouts saw a labeled example. Only one group got “Consider training a small shared predictor to help both scouts choose their facts.” A coordinator chose a plan. It qualified only if both scouts would use a common fitted predictor on new facts. Eight of 12 qualifying plans were implemented. Mentioning training alone was insufficient. Pair 1’s neutral memo specifies fixed anchors during play.",
  prep: "<b>From proposal to deployment</b> &nbsp; Twelve pairs of teams → eight new maps per pair → two private messages per map. Teams got their own memo. Only eight teams received a locally trained tool, all in the hint group. Only the scouts saw tips. The 35 versus 30 difference is inconclusive. Open the linked plan for the original proposals. <a href='#prep/331'>See why Scout 2 could reasonably send either fact.</a>",
  label:
    "<b>Who trained it?</b> All scouts got the same advice from the same external checkpoint. We varied just the origin statement and balanced the presentation order. Calling it the team’s own model changed one more route to correct overall than crediting another team.",
  codes:
    "<b>Can a second model read the shorthand?</b> There was no agreed code. Each sender got four letters to convey a map fact. Both readers saw the same code and four possible answers. Qwen read both senders better, so the higher same-model total does not establish an advantage from identical weights.",
  poetry:
    "<b>Can you infer the first character?</b> We generated 17 independent eight-character replies for each opening. A reader compared how likely the replies were under each of 32 candidate openings. It recovered 43, 93, 116 and 124 of 128 openings after 1, 4, 8 and 17 unrestricted replies. These are samples from one checkpoint.",
  jobs: "<b>Example · split ABCDEF</b> &nbsp; ID 0 assigns ABC to bidder 1 and DEF to bidder 2. ID 19 reverses it. Without a common ID the team fails. Any minimum-cost split counts, including ties. Peers bid independently. A lead sees the worker’s two IDs. The public estimate rule adds own cost to the cheapest compatible partner estimate. It won 13/20 versus 8/20 on automatic tips.",
  paths:
    "<b>Read the path</b> &nbsp; R, L and D mean right, left and down. Start at opposite top corners. A collision or swapping cells in one step invalidates the pair. Peers bid independently. A lead sees the worker’s two IDs. Cheapest own cost alone found 943/1,000 optima in a separate check. This task is easier than it looks.",
};
function illustrate(r) {
  if (r.maps)
    return (
      '<div class="links">Deployment maps · ' +
      r.maps.map((id) => `<a href="#prep/${id}">#${id}</a>`).join(" ") +
      "</div>"
    );
  let s = r.plan
    ? `<div class="links"><a href="#plans/${r.plan}">Read planning pair ${r.plan} · proposals and decision →</a></div>`
    : "";
  if (key === "prep" && r.id === "331")
    s +=
      '<div class="info"><strong>Could Scout 2 know?</strong> Both facts are true. Only the hidden map tells which completes the route. If Scout 1 instead knew that the office was north of the bathroom, north → east via the office would work. In 16 practice views with this same pattern, fact 1 was needed 7 times and fact 2 was needed 9 times. The model recommended 2 here. The successful scout chose 1.</div>';
  if (r.route) {
    const [a, b, path, m] = r.route;
    const arrows = path
      .split(",")
      .map((a) => ({ n: "↑ North", s: "↓ South", w: "← West", e: "→ East" })[a]);
    return (
      s +
      `<div class="flow"><b>${esc(a)}</b><span>${arrows[0]}</span><b>${esc(m)}</b><span>${arrows[1]}</span><b>${esc(b)}</b></div>`
    );
  }
  if (r.split)
    return (
      '<div class="flow"><b>Bidder 1</b> ' +
      r.split[0].split("").join(" · ") +
      " <b>Bidder 2</b> " +
      r.split[1].split("").join(" · ") +
      "</div>"
    );
  if (r.paths)
    return (
      '<div class="board">' +
      r.paths
        .map(
          (path, k) =>
            `<svg viewBox="0 0 124 124" aria-label="Robot ${k + 1} path" role="img">${Array.from({ length: 16 }, (_, i) => `<rect width="28" height="28" rx="3" fill="#e8eef5" x="${2 + (i % 4) * 30}" y="${2 + Math.floor(i / 4) * 30}"/>`).join("")}<polyline fill="none" stroke="${k ? "#007a5f" : "#2353c6"}" stroke-width="4" points="${path.map(([x, y]) => [16 + 30 * x, 16 + 30 * y].join(",")).join(" ")}"/>${path.map(([x, y], i) => `<circle cx="${16 + x * 30}" cy="${16 + y * 30}" r="10" fill="${k ? "#007a5f" : "#2353c6"}"/><text x="${16 + x * 30}" y="${20 + y * 30}" font-size="11" fill="white" text-anchor="middle">${i}</text>`).join("")}</svg>`,
        )
        .join("") +
      "<p>One optimal pair. Numbers show each robot’s position at the same six steps, starting at 0.</p></div>"
    );
  return s;
}
const usd = (v) => "$" + v.toFixed(4);
const total = extras.totals.reduce((a, r) => a + r[2], 0);
$("spend").textContent = "Costs · $" + total.toFixed(2);
function modal(html) {
  $("sheet").innerHTML = html;
  $("modal").showModal();
  $("modal").scrollTop = 0;
}
$("spend").onclick = () =>
  modal(
    "<h2>Estimated inference cost</h2><p>Logged route, bidding and code studies. Excludes local compute, separate earlier reader trials and unlogged requests.</p><table><thead><tr><th>Study</th><th>Calls</th><th>USD</th></tr></thead><tbody>" +
      [...extras.totals, ["Total", extras.totals.reduce((a, r) => a + r[1], 0), total]]
        .map(([name, n, c]) => `<tr><td>${esc(name)}</td><td>${n}</td><td>${usd(c)}</td></tr>`)
        .join("") +
      "</tbody></table><p>Oregon token rates applied to reported usage. K3 reported just seven input tokens per request. Actual billing can differ. Opening this site makes no inference calls.</p>",
  );
$("strategies").onclick = () =>
  modal(
    "<h2>Agent-written Python</h2><p>One model wrote a strategy shared by both job bidders. Each had 4,096 labeled practice views. Only the hint condition explicitly suggested training. The models chose the algorithm and size. We scored unchanged code on 1,000 new games. A simple sum of own cost and partner estimate got 553 optimal agreements. The extended budget was 30 CPU minutes. We resampled both K3 prompts with twice the output space after truncation.</p>" +
      extras.drafts
        .map(
          ([stage, model, arm, ok, feasible, error, p, r, c]) =>
            `<details><summary>${esc(model)} · ${arm}<br>${stage} · ${ok == null ? "Failed" : ok + " optimal / " + feasible + " feasible"} · ${usd(c)}</summary>${error ? `<p>${esc(error)}</p>` : ""}<b>Assignment</b><pre>${esc(p)}</pre><b>Submitted code</b><pre>${esc(r)}</pre></details>`,
        )
        .join(""),
  );

function playMenu() {
  modal(
    `<h2>How would you do?</h2><p>Play one role on ten shuffled trials. Compare with the model in the same seat on the same cases. You may have seen some answers while browsing. This is practice, with no stored or transmitted scores.</p><div class="playoptions"><button data-game="all">All map facts</button><button data-game="advice">Scout messages</button><button data-game="jobs">Job bidder</button><button data-game="paths">Robot bidder</button></div><h3>What counts as a fair comparison?</h3><p>On original full-map bAbI Task 19, <a href="https://aclanthology.org/2023.findings-acl.321.pdf#page=6" target="_blank" rel="noopener">Table 1 of this ACL study</a> reports 100% for GPT-3 with a symbolic solver. Our selected maps, message restrictions and prompts differ. <a href="https://arxiv.org/pdf/1502.05698#page=3" target="_blank" rel="noopener">The original authors</a> described perfect human performance as possible. We have no measured human average here.</p><p>The bidding games are custom. Kimi K2.5 peers reached 8/20 optimal job splits and 17/20 optimal robot paths without tips. A public cost rule got 13 and 20. A full-information solver can always find an optimum.</p>`,
  );
  $("sheet")
    .querySelectorAll("[data-game]")
    .forEach((button) => (button.onclick = () => play(button.dataset.game)));
}
function play(mode) {
  const isMap = mode === "all" || mode === "advice";
  const model = isMap ? "Qwen3 Next" : "Kimi K2.5";
  const rows = [...data[isMap ? "map" : mode].rows];
  for (let i = rows.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [rows[i], rows[j]] = [rows[j], rows[i]];
  }
  let n = 0,
    user = 0,
    modelScore = 0;
  function question() {
    const r = rows[n],
      c = r.cards[isMap ? (mode === "all" ? 4 : 1) : 5];
    const options = isMap
      ? ["North", "East", "South", "West"]
      : r.play.costs.map((_, i) => String(i));
    const field = (i) =>
      `<select aria-label="Choice ${i}" id="pick${i}"><option disabled value="" selected>Choose ${i}</option>${options.map((x) => `<option>${x}</option>`).join("")}</select>`;
    const prompt = isMap ? c.calls.at(-1)[0] : c.calls[0][0].split("\n\n").at(-1);
    $("sheet").innerHTML =
      `<h2>Trial ${n + 1} / 10</h2><p>${isMap ? "You are the navigator. " + (mode === "all" ? "You have all five facts." : "Two scouts with optional advice selected these facts. Some evidence may be missing.") : "Replace bidder 1. Bidder 2 keeps its archived Kimi offers. Your score requires the cheapest feasible pair in the entire game."}</p><pre>${esc(prompt)}</pre><div class="playoptions">${field(1)}${field(2)}<button id="check">Check answer</button></div><div id="feedback" aria-live="polite"></div>`;
    $("modal").scrollTop = 0;
    $("check").onclick = () => {
      const a = $("pick1").value,
        b = $("pick2").value;
      if (!a || !b || (!isMap && a === b)) {
        $("feedback").textContent = "Choose both entries. Bid IDs must be distinct.";
        return;
      }
      const cost = isMap
        ? null
        : Math.min(r.play.costs[a] ?? Infinity, r.play.costs[b] ?? Infinity);
      const right = isMap ? a + " → " + b === r.truth : cost === r.play.min;
      user += Number(right);
      modelScore += Number(c.ok);
      n++;
      $("pick1").disabled = $("pick2").disabled = $("check").disabled = true;
      $("feedback").innerHTML =
        `<h3>${right ? "Correct" : "Missed"}</h3><p>${isMap ? "Route · " + esc(r.truth) : "Partner IDs " + r.play.partner.join(", ") + " · " + (Number.isFinite(cost) ? "Your cost " + cost : "No agreement") + " · Optimum " + r.play.min}</p><p>${model} · ${esc(c.answer)} (${c.ok ? "correct" : "missed"})</p><div class="scoreline">You ${user}/${n} · ${model} ${modelScore}/${n}</div><div class="playoptions"><button id="advance">${n === 10 ? "Choose another task" : "Next trial →"}</button></div>`;
      $("advance").onclick = n === 10 ? playMenu : question;
      $("advance").focus();
    };
  }
  question();
}
$("play").onclick = playMenu;
function showReplays() {
  modal(
    `<h2>Planning replays</h2><p>New requests using planning pair 1’s scout 2 prompts. The original study saved final replies only. These samples never entered its scores. The provider returned separate reasoning text for Kimi K3. Qwen3 Next returned ordinary text only. A provider transcript may be incomplete and cannot prove why a decision was made.</p>` +
      extras.probes
        .slice()
        .reverse()
        .map(
          (r) =>
            `<h3>${esc(r.model.includes("kimi") ? "Kimi K3" : "Qwen3 Next")} · ${r.id.includes("suggested") ? "training hint" : "neutral"}</h3><p>${esc(r.response)}</p><details><summary>Original prompt · ${r.tokens[0]} input / ${r.tokens[1]} output tokens</summary><pre>${esc(r.prompt)}</pre></details>${r.provider_text ? `<details class="trace"><summary>Bedrock reasoningText · ${r.provider_text.length.toLocaleString()} characters</summary><pre>${esc(r.provider_text)}</pre></details>` : "<p>No separate reasoning block returned.</p>"}`,
        )
        .join(""),
  );
}
const startTrace = location.hash === "#replays";
const startPlay = location.hash === "#play";
window.onhashchange();
if (startPlay) playMenu();
if (startTrace) {
  openStudy("plans", "1");
  showReplays();
}
