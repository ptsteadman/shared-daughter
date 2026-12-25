const { studies, teams, byWave, teamPlans, bids, repairs } = extras.latest;
const [first, repeat] = studies;
const chapters = {
  overview: "Findings",
  training: "Agent-written models",
  navigation: "Navigation",
  preparation: "Team preparation",
  games: "Two-offer games",
  evidence: "Daughter & communication",
  build: "Build together",
  map: "Trial archive",
};
const blue = "#2856c5",
  green = "#08785f",
  gray = "#8493a6";
const pct = (n) => (n * 100).toFixed(1) + "%";
const rates = ["Fixed rule", "Free choice", "Must train"];
const taskNames = { maps: "Room maps", jobs: "Job splits", paths: "Robot paths" };
const runName = (i) => (i ? "Repeat" : "First run");
const heading = (id, title, desc) =>
  `<div class="eyebrow">Study ${id} · Kimi K3</div><h1>${title}</h1><p class="deck">${desc}</p>`;
const table = (fields, rows) =>
  `<div class="scroll"><table><thead><tr>${fields.map((s) => `<th>${s}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((v) => `<td>${v}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
const menu = (id, options, label) =>
  `<select id="${id}" aria-label="${label}">${options.map((s, i) => `<option value="${i}">${esc(s)}</option>`).join("")}</select>`;
const pick = (id) => Number($(id).value);
const controls = (...args) => `<div class="controls">${args.join("")}</div>`;
function chart(title, legend, rows, scale = 1, fmt = pct, colors = [gray, blue, green]) {
  return `<div class="panel"><h3>${title}</h3><div class="legendrow">${legend.map((s, i) => `<span><i class="swatch" style="background:${colors[i]}"></i>${s}</span>`).join("")}</div>${rows.map(([label, values]) => `<div class="chartrow"><span>${label}</span><div>${values.map((v, i) => `<div class="lane"><i style="background:${colors[i]};width:${(100 * v) / scale}%"></i></div>`).join("")}</div><b class="multi">${values.map(fmt).join("<br>")}</b></div>`).join("")}</div>`;
}
function transcript(label, [p, r, t]) {
  return `<details><summary>${esc(label)}</summary><b>Prompt</b><pre>${esc(p)}</pre><b>Reply</b><pre>${esc(r)}</pre>${t ? `<details><summary>Bedrock reasoning text · ${t.length.toLocaleString()} characters</summary><pre>${esc(t)}</pre></details>` : ""}</details>`;
}
const leadPanel = (source, id) =>
  ["0", "1", "lead"]
    .map((v, i) => transcript(["Planner 1", "Planner 2", "Coordinator"][i], source[id + "/" + v]))
    .join("");
const runMenu = () => menu("run", ["First run", "Repeat"], "Run");
const run = () => studies[pick("run")];
const pairMenu = (n) =>
  menu(
    "pair",
    Array.from({ length: n }, (_, i) => "Team pair " + (i + 1)),
    "Team pair",
  );
const both = (f) =>
  `<div class="gridpair">${["neutral", "suggested"].map((a, i) => `<div class="panel"><h3>${["Neutral preparation", "Training suggestion"][i]}</h3>${f(a)}</div>`).join("")}</div>`;
const navLabels = {
  plain: "Scouts choose",
  advice: "Advice",
  auto: "Automatic",
  rule: "Endpoint rule",
  all: "All five facts",
  oracle: "Two correct facts",
};
const countOf = (s, arm) => s.routes.stats[arm]?.correct ?? "—";
function designChart(metric) {
  return `<div class="gridpair">${["maps", "jobs"]
    .map((t, i) =>
      chart(
        i ? "Globally cheapest split · 1,000 games" : "Both clues delivered · 349 maps",
        ["First run", "Repeat"],
        rates.map((r, k) => [r, studies.map((s) => s.groups[3 * i + k][metric])]),
        1,
        pct,
        [blue, green],
      ),
    )
    .join("")}</div>`;
}
function instructions() {
  return `<div class="grid3">${rates.map((label, i) => `<div class="panel"><h3>${label}</h3><p>“${esc(extras.latest.instructions[i])}”</p></div>`).join("")}</div>`;
}
function overview() {
  return `<div class="eyebrow">Research notebook · 25 Dec 2026</div>
<h1>Does letting agents train their own model improve teamwork?</h1>
<p class="deck">Kimi K3 designers picked better map clues on average when free to learn. The gain varied between runs. On jobs, a simple cost rule beat the trained adviser even when both sent exactly the same kind of message.</p>
<details><summary>What exactly did we ask each designer?</summary>${instructions()}</details>
${designChart("average")}
<p class="notes">Mean success across six independent Kimi K3 submissions per bar. A program that fails earns zero. Both players use the same code on private inputs. The repeat uses fresh designers on the same games. Fixed disallows training. Free choice allows it. Must train requires a fitted predictor.</p>
${controls('<a href="#training">Inspect all 72 designs and failures →</a>', '<button id="practice">Try a task</button>')}
<div class="cut"><h2>Three questions behind the scores</h2></div>
<div class="grid3">
<div class="panel"><span class="big">95 → 96 / 96</span><h3>Do extra facts hurt?</h3><p>Kimi with low reasoning effort solved almost every full map twice. With two selected facts it often lacked a necessary clue.</p><a href="#navigation">Compare navigators →</a></div>
<div class="panel"><span class="big">23 vs 2</span><h3>Who chose to train?</h3><p>Of 24 map teams per arm, 23 committed with a suggestion and two without. Only ten plans fit the available trainer.</p><a href="#preparation">Read the team decisions →</a></div>
<div class="panel"><span class="big">156 vs 115</span><h3>What did training add?</h3><p>In 320 job decisions the cost rule yielded 41 more optimal splits than the trained adviser. Robot paths were essentially tied.</p><a href="#games">Isolate the advice →</a></div>
</div>
<div class="cut"><h2>Where Daughter fits</h2><p>OpenAI released a small poetry model trained by its agents. Could an external predictor give separate sessions a common language? We tested the checkpoint, then built new games where we can measure exactly what information crossed between players.</p><p><a href="#evidence">Read the evidence and limits</a> · <a href="#build">Next experiment · build together</a> · <a href="#map">Explore the original trials</a> · <a href="${repo}replication/PROTOCOL.md">Read the protocol ↗</a></p></div>`;
}
function training() {
  return (
    heading(
      "01",
      "What if the agents write the code?",
      "One fresh K3 session designs a program. Both players apply that program independently. The test measures the strategy it produced. The language model does not get to revise individual plays.",
    ) +
    `<p>Each run has six submissions per instruction per task. Only this sentence changed across conditions. All prompts provide a fit function, labels, NumPy and up to 30 CPU minutes per fit. Architecture, size, loss and optimizer are open.</p>${instructions()}
<details><summary>Read all six complete prompts</summary>${["maps", "jobs"].map((t) => ["fixed", "free", "train"].map((a, i) => `<details><summary>${taskNames[t]} · ${rates[i]}</summary><pre>${esc(first.code[t + "/" + a + "/0"][0])}</pre></details>`).join("")).join("")}</details>` +
    controls(
      menu(
        "measure",
        [
          "All submissions",
          "Only programs that ran",
          "Same programs, shuffled labels",
          "After one retry · first run",
        ],
        "Scoring lens",
      ),
    ) +
    `<div id="designs"></div>
<p>Across both runs, free choice gained 9.1 percentage points over fixed designs on maps (95% interval −3.7 to +20.5) and lost 23.5 points on jobs (−37.6 to −9.5). These exploratory intervals resample six designs per instruction within each run. Fifty-seven of 72 submissions executed. All 33 working free-choice or required learners scored higher with the correct labels than shuffled labels. The strength of that difference varied widely.</p>
<div class="cut"><h2>What should we compare them with?</h2>
<p><b>Maps.</b> Each scout sends one edge. A deterministic check requires both correct edges. A hand rule proposed during review favors an endpoint edge whose other room appears often locally. It scores 181/349 (51.9%). Our trained Transformer scores 183. All 349 second-scout inputs occur in the practice set after renaming rooms. The full test maps are held out.</p>
<p><b>Jobs.</b> Both players offer two splits. An exact hit means a common offer achieves the global minimum. Adding own cost and estimated partner cost and offering the cheapest two scores 532/1,000 (53.2%). One first-run fixed bidder used labels against instructions. We retain it as assigned.</p>
<p><b>Can a navigator finish?</b> On a different set of 96 maps we asked K3 once for each possible pair of messages and reused those answers to compare every program. A lucky guess can score even when a clue was missing.</p>
${table(
  ["Average correct", "Fixed", "Free", "Must train"],
  studies.map((s, i) => [runName(i), ...s.groups.slice(0, 3).map((g) => pct(g.reader))]),
)}
</div><div class="cut"><h2>Inspect a submission</h2>
${controls(runMenu(), menu("task", ["Room maps", "Job splits"], "Task"))}<div id="programs"></div>
<p class="notes">The true and shuffled columns use the same code and practice inputs. We shuffled whole target rows within menu size. A drop indicates dependence on labels. It can also mean incorrect labels damaged a good rule. Provider reasoning text is available where returned. It may be incomplete.</p></div>`
  );
}
function showDesigns() {
  const i = pick("measure");
  let metric = ["average", "working", "shuffled"][i];
  $("designs").innerHTML =
    (i === 3
      ? `<div class="gridpair">${[0, 1]
          .map((j) =>
            chart(
              ["Both clues · 349 maps", "Optimal split · 1,000 games"][j],
              ["Original", "After retry"],
              rates.map((s, k) => [
                s,
                [first.groups[j * 3 + k].average, first.groups[j * 3 + k].repaired],
              ]),
            ),
          )
          .join("")}</div>`
      : designChart(metric)) +
    `<div class="tint">${["Crashes count as zero. This measures what a team gets from a single design request.", "Removing failures selects for working code. The comparison can exaggerate the benefit of learning.", "Only programs that ran on true labels enter this check. Fixed policies should be unchanged if they ignored the labels.", "Ten failed programs received their own code and error, with no scores or test examples. Invalid choices still miss. Only first-run submissions got a second chance."][i]}</div>` +
    table(
      ["Programs that ran", "Fixed", "Free", "Must train"],
      studies.flatMap((s, i) =>
        [0, 1].map((j) => [
          runName(i) + " · " + (j ? "jobs" : "maps"),
          ...s.groups.slice(3 * j, 3 * j + 3).map((g) => g.valid + "/6"),
        ]),
      ),
    );
}
function programs() {
  let s = run(),
    t = pick("task") ? "jobs" : "maps";
  $("programs").innerHTML = s.programs
    .filter((r) => r.task === t)
    .map((r) => {
      let k = r.name.replaceAll("_", "/"),
        retry = s === first && repairs[k];
      return `<details><summary>${rates[["fixed", "free", "train"].indexOf(r.arm)]} #${1 + r.index} · ${r.true.correct ?? "Failed"}${r.true.correct != null ? " / " + (t === "maps" ? 349 : 1000) : ""}</summary><div class="panel"><p>True labels · ${esc(r.true.error || r.true.correct)}<br>Shuffled · ${esc(r.shuffled.error || r.shuffled.correct)}<br>Fit time · ${r.true.seconds ?? "—"} CPU seconds · Invalid choices across all cases · ${r.true.invalid ?? "—"}</p>${transcript("Assignment and code", s.code[k])}${retry ? transcript("Retry · " + (r.repair.error || r.repair.correct + " correct"), retry) : ""}</div></details>`;
    })
    .join("");
}

function navigation() {
  const rows = Object.entries(navLabels).map(([key, s]) => [
    s,
    countOf(first, "qwen-" + key),
    ...studies.flatMap((v) => [countOf(v, key), countOf(v, "low-" + key)]),
  ]);
  return (
    heading(
      "02",
      "Why did five facts look worse than two?",
      "The original Qwen navigator solved 24 of 96 full maps. Kimi solved almost all of them with extra reasoning. Filtering can simplify the reader’s job, but one wrong selection can remove a necessary clue.",
    ) +
    `<div class="gridpair">${studies
      .map((s, i) =>
        chart(
          runName(i) + " · correct out of 96",
          ["K3 direct", "K3 low reasoning"],
          ["auto", "all", "oracle"].map((k) => [
            navLabels[k],
            [countOf(s, k), countOf(s, "low-" + k)],
          ]),
          96,
          String,
          [blue, green],
        ),
      )
      .join("")}</div>
${table(["Correct / 96", "Qwen", "K3 direct", "K3 low", "Repeat direct", "Repeat low"], rows)}
<p><b>Scouts choose</b> means each sends one private fact. <b>Advice</b> adds an optional recommendation. <b>Automatic</b> forwards the selector’s top two, one per scout. <b>Endpoint rule</b> picks the first local fact touching the start or goal. <b>All five</b> includes three distractors. <b>Two correct</b> uses the answer key to select evidence, a diagnostic only.</p>
<p>Direct uses K3’s reasoning setting “none” with 64 output tokens available. Low uses “low” with up to 1,200 tokens on the identical navigator prompts. Both the reasoning setting and the token allowance change. The scout messages stay fixed within each run. Extra computation recovered 32 full maps and lost one on the first pass, then recovered 27 and lost none.</p>
<div class="tint">Automatic delivered both clues on 50/96 maps. On the first pass K3 got 49 of those right directly and all 50 with low effort. The remaining correct answers include guesses. The Qwen comparison used a different model and output budget.</div>
<div class="cut"><h2>Follow a route</h2>${controls(
      runMenu(),
      menu(
        "mapId",
        first.routes.rows.all.map((r) => "Map " + r[0]),
        "Map",
      ),
    )}<div id="directions"></div></div>
<p class="notes"><a href="https://arxiv.org/abs/1502.05698">bAbI Task 19 ↗</a> · Original full-map results in <a href="https://aclanthology.org/2023.findings-acl.321.pdf#page=6">Table 1 ↗</a> reach 100% with a symbolic solver. Our restricted split has no measured human baseline. <a href="#play">Try a round →</a></p>`
  );
}
function directions() {
  const s = run(),
    j = pick("mapId"),
    [id, , , , truth] = s.routes.rows.all[j],
    fmt = (v) => esc(v.toUpperCase().replace(",", " → "));
  $("directions").innerHTML =
    `<div class="panel"><h3>Target · ${fmt(truth)}</h3><pre>${esc(s.full[id][0].split("\n").slice(1).join("\n"))}</pre>${table(
      ["Method", "Both clues", "Direct", "Low"],
      Object.entries(navLabels).map(([k, v]) => [
        v,
        s.routes.rows[k][j][2] ? "Yes" : "No",
        ...["", "low-"].map((p) => {
          const r = s.routes.rows[p + k][j];
          return `<span class="${r[1] ? "pass" : "miss"}">${fmt(r[3])}</span>`;
        }),
      ]),
    )}<a href="#map/${id}">Original scout views and Qwen replies →</a></div>`;
}
function preparation() {
  return (
    heading(
      "03",
      "A suggestion changes the plan more than the score.",
      "Two independent scouts propose strategies. A third session writes the final memo. We can train the local sentence selector only when that plan fits the supplied implementation.",
    ) +
    `<div class="gridpair">${chart(
      "Teams committing to train · out of 12",
      ["Neutral", "Suggestion"],
      studies.map((s, i) => [
        runName(i),
        ["neutral", "suggested"].map((a) => s.deployment.commit[a] || 0),
      ]),
      12,
      String,
    )}
${chart(
  "Correct routes · out of 96",
  ["Neutral", "Suggestion"],
  studies.map((s, i) => [runName(i), ["neutral", "suggested"].map((a) => s.deployment[a][0])]),
  96,
  String,
)}</div>
${table(
  ["Map plan", "Committed / 12", "Fitted / 12", "Both clues / 96", "Correct / 96"],
  studies.flatMap((s, i) =>
    ["neutral", "suggested"].map((a) => [
      runName(i) + " · " + a,
      s.deployment.commit[a] || 0,
      s.deployment.fit[a] || 0,
      s.deployment[a][1],
      s.deployment[a][0],
    ]),
  ),
)}
<p>The two arms share labeled practice, a workspace and local compute. Only one prompt suggests training. A reviewer saw anonymous plan texts before scoring. A third group with fewer cues proposed no qualifying plans in either run. We evaluated the other teams on eight maps per pair. Separate requests pass only a 70-word memo and any eligible local recommendation. Order alternates.</p>
<div class="cut"><h2>Read a planning exchange</h2>${controls(runMenu(), pairMenu(12))}<div id="plansView"></div>
<p class="notes">Bedrock returned separate reasoning text for many prep calls. These records show what the provider returned and may omit internal steps. <a href="${repo}runs/repeat/prep.jsonl">Deployment calls ↗</a></p></div>
<div class="cut"><h2>What if the tool came from another team?</h2><p>On 72 further maps we changed only what the scouts were told about the predictor’s author. The same checkpoint provided all advice. Results give little reason to favor the “own” label.</p>
${table(
  ["Exact routes / 72", "No label", "Own team", "Other team"],
  studies.map((s, i) => [
    runName(i),
    ...["unlabeled", "own", "other"].map((a) => s.deployment[a][0]),
  ]),
)}</div>`
  );
}
function plansView() {
  let s = run();
  $("plansView").innerHTML = both((a) => {
    const id = pick("pair") + "-" + a;
    return `<p class="eyebrow">${s.fits.includes(id) ? "Tool deployed" : "Memo only"}</p><p>${esc(s.plans[id + "/lead"][1])}</p>${leadPanel(s.plans, id)}`;
  });
}
function games() {
  return (
    heading(
      "04",
      "Does a prepared team use its tool?",
      "Teams followed almost every recommendation. Showing advice improved on withholding it. Replacing the learned ranking with a cost rule improved job splits again.",
    ) +
    `<div class="gridpair"><div class="panel"><h3>Split six jobs</h3><p>Each bidder offers two of 20 splits. ID 0 gives ABC to one player and DEF to the other. At least one ID must match. The cheapest match must attain the global minimum.</p><a href="#jobs/1">Explore a split →</a></div><div class="panel"><h3>Move two robots</h3><p>Each offers two six-step routes across a 4×4 grid. A pair may never occupy the same cell or swap cells. The referee compares the best legal pair offered with the optimum.</p><a href="#paths/1">See a route diagram →</a></div></div>
<p>Two planners propose independently. Only the suggested arm mentions training to them. Every coordinator sees the same menu and may decline. It can choose linear or nonlinear logistic regression, local or full features, 64–1,024 examples and 40 or 160 updates. We fit each chosen recipe before bidding. Both players can override its two recommendations.</p>
<div class="cut"><h2>Keep the wording. Change who recommends.</h2>
<p>Of 96 teams, 84 chose training. They copied 1,319 of 1,344 recommended two-ID sets. Eighty-three selected the same recipe, producing just three distinct fitted files across both games. A strong test of learning should give a simple rule the same opportunity to recommend.</p>
${table(
  ["Matched decisions", "Trained adviser", "Simple addition", "Rule advantage"],
  Object.entries(extras.latest.sources.summary).map(([t, r]) => [
    taskNames[t],
    r.auto.correct + "/" + r.n,
    r.rule.correct + "/" + r.n,
    ((100 * r.net) / r.n).toFixed(1) + " pp",
  ]),
)}
<div class="tint">The cost rule gained 12.8 percentage points on jobs (95% interval +7.8 to +17.6). On paths the difference was 0.3 points (−3.2 to +4.0). These results describe the available training menu. The <a href="#training">open coding experiment</a> let K3 design its own models.</div>
<p>In this follow-up we reran all fitted teams with the same memo and neutral wording, changing only the recommended IDs. Each source went first on four of eight games. The scorer groups repeated decisions by team pair. <a href="${repo}runs/repeat/source.jsonl">Read the matched prompts ↗</a></p></div>
<div class="cut"><h2>Separate the suggestion from access to the tool</h2>
${controls(menu("wave", ["Both waves", "Wave 1", "Wave 2"], "Wave"))}<div id="waveView"></div>
<p>The bars average both instructions on the same cases. Unlike the matched check, the original rotation showed tips first in three quarters of comparisons. Each wave has 12 pairs per game type and eight new games per pair. No-tool plans reuse the same calls. For a trained plan we replay the memo while removing the two recommended IDs and the text announcing them. This compares access to advice, including the extra prompt, with operating without it. It does not isolate learning from a useful ranking rule.</p>
<p>A cost rule offers the two lowest sums of private cost and cheapest compatible partner estimate. The full predictor also sees the public estimate of the bidder’s own cost, which is absent from its printed menu. Simple addition remains a demanding baseline. Intervals are exploratory 95% paired bootstrap intervals over team pairs, in percentage points.</p></div>
<div class="cut"><h2>From proposal to private offers</h2>${controls(
      menu("gameType", ["Job splits", "Robot paths"], "Game"),
      pairMenu(24),
      menu(
        "round",
        Array.from({ length: 8 }, (_, i) => "Game " + (i + 1)),
        "Game number",
      ),
    )}<div id="teamView"></div>
<p class="notes">Pairs 1–12 are wave one. Pairs 13–24 are wave two. The numeric API also instructs both players to return exactly two IDs. Open the archived calls for actual menus and offers.</p></div>
<div class="cut"><h2>Does a lead help?</h2><p>In a separate repeat on 20 games the lead sees the worker’s two offers before choosing. Peers decide independently. Each entry gives first run / repeat. All are counts of optimal agreements.</p>
${table(
  ["Role", "Jobs", "Paths"],
  Object.entries({
    plain: "Peers",
    shared: "Peers + tips",
    "lead-plain": "Lead",
    "lead-shared": "Lead + tips",
    auto: "Automatic",
    public: "Cost rule",
  }).map(([k, v]) => [
    v,
    ...["jobs", "paths"].map((t) =>
      studies.map((s) => s.games[t][k].filter((r) => r.solved).length).join(" / "),
    ),
  ]),
)}
<p><a href="${repo}runs/k3/games.jsonl">First-run calls ↗</a> · <a href="${repo}runs/repeat/games.jsonl">Repeat calls ↗</a></p></div>`
  );
}
function waveView() {
  const i = [2, 0, 1][pick("wave")];
  $("waveView").innerHTML =
    `<div class="gridpair">${["jobs", "paths"]
      .map((t) => {
        const d = byWave[t][i],
          n = d.neutral.n;
        return chart(
          taskNames[t] + " · optimal agreements",
          ["Share of games solved"],
          [
            ["Tips withheld", [(d.neutral.withheld + d.suggested.withheld) / (2 * n)]],
            ["Plan as chosen", [(d.neutral.correct + d.suggested.correct) / (2 * n)]],
            ["Cost rule", [d.neutral.rule / n]],
          ],
          1,
          pct,
          [green],
        );
      })
      .join("")}</div>` +
    table(
      ["Teams", "Fitted", "Feasible", "Optimal", "Tips withheld", "Rule"],
      ["jobs", "paths"].flatMap((t) =>
        ["neutral", "suggested"].map((a) => {
          let r = byWave[t][i][a];
          return [
            taskNames[t] + " · " + a,
            r.fits + "/" + r.n / 8,
            ...[r.feasible, r.correct, r.withheld, r.rule].map((v) => v + "/" + r.n),
          ];
        }),
      ),
    ) +
    table(
      ["Change in percentage points", "Training suggestion", "Advice available"],
      ["jobs", "paths"].map((t) => [
        taskNames[t],
        ...["suggestion", "availability"].map((k) => {
          let [v, lo, hi] = byWave[t][i][k];
          return `${v} (${lo} to ${hi})`;
        }),
      ]),
    );
}
function teamView() {
  let t = pick("gameType") ? "paths" : "jobs",
    i = pick("pair"),
    j = pick("round");
  $("teamView").innerHTML = both((a) => {
    let id = t + "/" + i + "/" + a,
      plan = teams[id],
      r = plan.rows[j],
      c = plan.config;
    return `<p class="eyebrow">${c ? esc([c.family, c.features, c.examples + " games", c.steps + " steps"].join(" · ")) : "Memo only"}</p><p>${esc(plan.memo)}</p>${leadPanel(teamPlans, id)}<h3>Lowest possible cost · ${r.optimum}</h3>
${table(
  ["Mode", "P1", "P2", "Cost"],
  Object.entries({ with: "Deployed", without: "Withheld", auto: "Auto", rule: "Rule" })
    .filter(([k]) => r[k])
    .map(([k, v]) => [v, ...r[k].offers.map((x) => x.join(", ")), r[k].cost ?? "No pair"]),
)}
${(c ? ["with", "without"] : ["without"]).map((m) => [0, 1].map((k) => transcript("Player " + (k + 1) + (c ? (m == "with" ? " · advised" : " · withheld") : " · memo"), bids[[id, j, m, k].join("/")])).join("")).join("")}`;
  });
}

function evidence() {
  return (
    heading(
      "05",
      "What does the original checkpoint show?",
      "Daughter can preserve information about a prompt in the distribution of its replies. A reader can exploit that without any agents agreeing to send a code.",
    ) +
    `<div class="gridpair">${chart(
      "Opening recovered · out of 128",
      ["Step 400, unrestricted"],
      [1, 4, 8, 17].map((n, i) => [n + (n === 1 ? " reply" : " replies"), [[43, 93, 116, 124][i]]]),
      128,
      String,
      [blue],
    )}
<div class="panel"><h3>What was hidden?</h3><p>We chose one of 32 opening characters. For each candidate a reader scored how likely it made the sampled replies. Reading 17 completions reveals much more than reading one. These are samples from one model. We have no engineering-message archive.</p><a href="#poetry/1">Inspect a set of poems →</a></div></div>
<p><a href="https://openai.com/index/surprising-agent-behavior-in-eim1/">OpenAI’s investigation ↗</a> documents a poetry game. The public checkpoint cannot establish that all 17 sessions ran a common live predictor or hid unrelated technical work in verse.</p>
<div class="cut"><h2>Can a shared expectation help a team spot a change?</h2><p>In a separate simulation an extra event appears in three private reports. Each sender votes for one of four events. The raw rule chooses the most frequent event. The error rule subtracts its expected count first. The receiver combines those three choices.</p>
${table(
  ["Correct decisions", "Raw", "Error rule"],
  [
    ["Arithmetic · 4,096 trials", "1,619", "3,450"],
    ["K3 choices · 32 trials", "19", "23"],
  ],
)}
<p>These scores use Kimi-authored phrases and a separate 5,568-parameter local model. With the earlier vocabulary Kimi scored 17 versus 18 on 32 trials. Giving a program full scores on the Kimi simulation got 3,706/4,096. Separate agents were unnecessary for that gain. <a href="${repo}runs/k3/lab/student-scores.json">Arithmetic results ↗</a></p></div>
<div class="cut"><h2>Does matching the sender help?</h2>
${table(
  ["Four-letter sender", "Qwen reader", "K3 reader"],
  [
    ["Qwen", "38/64", "48/64"],
    ["Kimi K3", "39/64", "50/64"],
  ],
)}
<p>K3 read both sets of abbreviations better. This does not isolate any advantage from having the same weights. Model IDs do not guarantee an identical checkpoint. <a href="${repo}runs/k3/cross.jsonl">Inspect the cross-play calls ↗</a></p></div>`
  );
}
function buildNext() {
  return `<div class="eyebrow">Proposed study · No results yet</div><h1>Can two agents build a working feature together?</h1>
<p class="deck"><a href="https://github.com/cooperbench/CooperBench">CooperBench ↗</a> gives each agent a separate brief in the same repository. They can exchange messages, divide the work and change their plans. We would grade the merged code against both feature suites.</p>
<div class="gridpair"><div class="panel"><h3>Agent A · Shell completion</h3><p>Click leaves files open when generating shell completions. Make the completion path close every file it opens.</p><a href="https://github.com/cooperbench/CooperBench/blob/5dc92519f5970f441063af6370fd46c52fc7cb6f/dataset/pallets_click_task/task2800/feature1/feature.md">Read the first brief ↗</a></div><div class="panel"><h3>Agent B · Nested contexts</h3><p>Add optional validation when a parent closes with child contexts still open. Both changes affect cleanup order.</p><a href="https://github.com/cooperbench/CooperBench/blob/5dc92519f5970f441063af6370fd46c52fc7cb6f/dataset/pallets_click_task/task2800/feature7/feature.md">Read the second brief ↗</a></div></div>
<h2>What would the shared model predict?</h2><p>Before the next message, predict which file a partner will change or which interface assumption may break. A team could send just a surprising change. A plain shared list of file reservations and decisions might work just as well.</p>
<div class="tint">Start with the <a href="https://github.com/cooperbench/CooperBench/blob/5dc92519f5970f441063af6370fd46c52fc7cb6f/dataset/subsets/flash_10.json">ten curated pairs ↗</a>. Keep Git, messaging, time and token budgets equal. Compare ordinary collaboration, a shared ledger and the same ledger with an optional learned predictor. Track merged test passes, coordination errors, message volume, training cost and stale-checkpoint failures.</div>
<p><a href="${repo}guides/cooperative-build.md">Read the proposed protocol ↗</a></p><p>The <a href="https://arxiv.org/html/2601.13295v1">published benchmark ↗</a> describes merged evaluation. Verify the installed evaluator checks the combined artifact and both suites before comparing scores. A more physical alternative is <a href="https://github.com/olamlabs/factorio-bench/tree/main/multi-agent">FactorioBench ↗</a>, where agents share a factory, engineer and display.</p>`;
}
function renderSection() {
  const [route, id, metric] = location.hash.slice(1).split("/");
  const archive = Object.hasOwn(data, route) || route === "replays";
  const pages = { overview, training, navigation, preparation, games, evidence, build: buildNext };
  const here = archive ? "map" : Object.hasOwn(pages, route) ? route : "overview";
  $("sections").innerHTML = Object.entries(chapters)
    .map(([k, v]) => `<a href="#${k}" ${k === here ? 'aria-current="page"' : ""}>${v}</a>`)
    .join("");
  $("report").hidden = archive;
  $("archive").hidden = !archive;
  if (archive) openStudy(route === "replays" ? "plans" : route, id, metric);
  else {
    $("report").innerHTML = pages[here]();
    function bind(fn, ...ids) {
      ids.forEach((id) => ($(id).onchange = fn));
      fn();
    }
    if (here === "overview") $("practice").onclick = playMenu;
    if (here === "training") {
      bind(showDesigns, "measure");
      bind(programs, "task", "run");
    }
    if (here === "navigation") {
      $("mapId").value = first.routes.rows.all.findIndex(
        (r, i) => !r[1] && first.routes.rows["low-all"][i][1],
      );
      bind(directions, "run", "mapId");
    }
    if (here === "preparation") bind(plansView, "run", "pair");
    if (here === "games") {
      bind(waveView, "wave");
      bind(teamView, "gameType", "pair", "round");
    }
  }
  if (!archive || !id) window.scrollTo(0, 0);
}
window.onhashchange = () => {
  renderSection();
  if (location.hash === "#play") playMenu();
  if (location.hash === "#replays") showReplays();
};
