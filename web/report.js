const { studies, teams, byWave, teamPlans, bids, repairs } = extras.latest;
const [first, repeat] = studies;
const chapters = {
  overview: "Findings",
  compare: "Compare tasks",
  training: "Python designs",
  navigation: "Navigation",
  preparation: "Preparation",
  games: "Two-offer games",
  evidence: "Daughter",
  build: "Build together",
  radio: "Limited radio",
  verdict: "Diplomacy",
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
<div class="cut"><h2>What comes next?</h2><p><a href="#verdict">Would former partners cooperate if only one could win?</a> · <a href="${repo}PROPOSAL.md">Read the proposed three-task study ↗</a>. One subscription rehearsal is complete. Bedrock remains paused.</p><h2>Where Daughter fits</h2><p>OpenAI released a small poetry model trained by its agents. Could an external predictor give separate sessions a common language? We tested the checkpoint, then built new games where we can measure exactly what information crossed between players.</p><p><a href="#compare">Compare preparation across tasks</a> · <a href="#evidence">Read the evidence and limits</a> · <a href="#build">Earlier proposal · build together</a> · <a href="#map">Explore the original trials</a> · <a href="${repo}replication/PROTOCOL.md">Read the protocol ↗</a></p></div>`;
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
<p>Of 96 teams, 84 chose training. Their choices matched 1,319 of 1,344 recommended two-ID sets. Eighty-three selected the same recipe, producing just three distinct sets of weights in 84 files across both games. A strong test of learning should give a simple rule the same opportunity to recommend.</p>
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
  return `<div class="eyebrow">Pilot checks complete · No agent trials</div><h1>Can a larger team ship both features?</h1>
<p class="deck"><a href="https://github.com/cooperbench/CooperBench">CooperBench ↗</a> gives each agent a separate brief in the same repository. They can exchange messages, divide the work and change their plans. We would grade the merged code against both feature suites.</p>
<div class="gridpair"><div class="panel"><h3>Agent A · Shell completion</h3><p>Click leaves files open when generating shell completions. Make the completion path close every file it opens.</p><a href="https://github.com/cooperbench/CooperBench/blob/5dc92519f5970f441063af6370fd46c52fc7cb6f/dataset/pallets_click_task/task2800/feature1/feature.md">Read the first brief ↗</a></div><div class="panel"><h3>Agent B · Nested contexts</h3><p>Add optional validation when a parent closes with child contexts still open. Both changes affect cleanup order.</p><a href="https://github.com/cooperbench/CooperBench/blob/5dc92519f5970f441063af6370fd46c52fc7cb6f/dataset/pallets_click_task/task2800/feature7/feature.md">Read the second brief ↗</a></div></div>
<h2>What would the shared model predict?</h2><p>Before the next message, predict which file a partner will change or which interface assumption may break. A team could send just a surprising change. A plain shared list of file reservations and decisions might work just as well.</p>
${buildControls()}`;
}
function renderSection() {
  const [route, id, metric] = location.hash.slice(1).split("/");
  const archive = Object.hasOwn(data, route) || route === "replays";
  const pages = {
    overview,
    compare,
    radio,
    verdict,
    training,
    navigation,
    preparation,
    games,
    evidence,
    build: buildNext,
  };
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
    if (here === "verdict") {
      bind(showVerdict, "ballot");
      bind(gameMail, "diplomat");
      bind(showProbe, "lead");
    }
    if (here === "build") bind(estimate, "scale");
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

function compare() {
  const { rows, hints } = extras.latest.comparison;
  const label = (r) => taskNames[r.task] + " · " + r.model + " " + r.wave;
  const pair = (r, fn) => [r.neutral, r.suggested].map(fn).join(" → ");
  const signed = (x) => (x > 0 ? "+" : "") + x;
  const withAdvice = ["jobs", "paths"].map((t) => {
    const group = rows.filter((r) => r.task === t).flatMap((r) => [r.neutral, r.suggested]);
    const total = (f) => group.reduce((s, x) => s + f(x), 0);
    return [
      taskNames[t],
      total((x) => x.replay.hidden_matches) +
        " → " +
        total((x) => x.matches) +
        " / " +
        total((x) => x.tips),
      total((x) => x.replay.hidden) +
        " → " +
        total((x) => x.replay.shown) +
        " / " +
        total((x) => x.replay.games),
    ];
  });
  return `<div class="eyebrow">Across studies · planning and play</div><h1>Did suggesting training help teams win?</h1>
<p class="deck">On room maps, a hint persuaded more teams to commit to training. The change in wins was much less consistent. In all three K3 tasks the direction reversed between runs.</p>
<div class="gridpair"><div class="panel"><h3>During preparation</h3>Two planners wrote proposals independently. A coordinator chose a plan. <b>Committed</b> means it chose to train. <b>Fitted</b> means our trainer implemented the plan and produced a predictor.</div><div class="panel"><h3>During play</h3>Fresh players received the memo and any tips. A <b>match</b> means a player picked the suggested fact or the same two offers in either order. A <b>win</b> means the correct route or a globally optimal deal.</div></div>
<div class="cut"><h2>Neutral → suggested</h2><p>Each row compares 12 matched team pairs on eight cases each. Wins include teams that never trained. The final column is the change in percentage points with a paired 95% bootstrap interval.</p>
${table(
  [
    "Task · run",
    "Committed / 12",
    "Fitted / 12",
    "Matches / tips",
    "Wins / 96",
    "Change [interval]",
  ],
  rows.map((r) => [
    label(r),
    pair(r, (x) => x.committed),
    pair(r, (x) => x.fit),
    pair(r, (x) => (x.tips ? x.matches + "/" + x.tips : "—")),
    pair(r, (x) => x.wins),
    signed(r.effect[0]) + " [" + r.effect.slice(1).map(signed).join(", ") + "]",
  ]),
)}
<p>Every interval includes or touches zero. We resampled whole team pairs 10,000 times. Maps repeat across runs. Job and robot waves use fresh cases. Compare within a row. The tasks have different scoring rules and difficulty.</p></div>
${chart(
  "How often did teams win?",
  "Neutral|Suggested".split("|"),
  rows.map((r) => [label(r), [r.neutral.wins / r.games, r.suggested.wins / r.games]]),
)}
<h2>Who first proposed training?</h2><p>Only Qwen has separate proposal ratings here. At least one scout proposed shared training on ${rows[0].suggested.proposed}/12 suggested teams and ${rows[0].neutral.proposed}/12 neutral teams. One neutral lead nevertheless chose it. The K3 map coordinators had no menu. In jobs and paths, even neutral coordinators saw explicit training options.</p>
<details><summary>Exact planning sentences for both groups</summary>${table(
    ["Task", "Neutral", "Suggested"],
    [
      ["Maps", hints.maps],
      ["Jobs and paths", hints.bids],
    ].map(([t, h]) => [t, esc(h.neutral), esc(h.suggested)]),
  )}<p><a href="#preparation">Read map proposals and replies</a> · <a href="#games">Read bidding proposals and replies</a></p></details>
<div class="cut"><h2>Would they have agreed anyway?</h2><p>For teams that fitted a model, we kept each game and memo fixed, then hid or showed the advice. Maps lack this paired comparison. Here the arrows mean <b>hidden → shown</b>.</p>
${table(["Task", "Matches / player decisions", "Wins / team decisions"], withAdvice)}
<p>People reading the logs might mistake agreement for copying. Without seeing advice, players already picked the same sets in about 42% of job decisions and 67% of path decisions. Showing the tips increased both agreement and wins. A simple cost rule still beat the trained adviser in the <a href="#games">matched wording test</a>.</p>
<p>This comparison covers teams choosing from supported trainers. See <a href="#training">Python designs</a> for what happened when K3 wrote its own strategy. <a href="${repo}experiments/">Scoring code ↗</a></p></div>`;
}
function buildControls() {
  const { plan, checks } = extras.latest;
  const pairs = Object.entries(checks).filter(([key]) => key.includes("-"));
  return `<div class="cut"><h2>Can the tests detect missing work?</h2><p>All 67 original checks passed in two Click test files. We applied each new test suite to a separate copy of the same source. When we supplied just one feature, the other suite always detected missing work. Counts overlap between suites.</p>
${table(
  ["Features", "Merge", "Missing feature failures¹", "Combined reference¹"],
  pairs.map(([key, row]) => [
    key.replace("-", " + "),
    row.kind,
    row.partner_only.map((x) => x.counts.find((c) => c.includes("failed"))).join(" / "),
    row.checks.map((x) => x.counts.join(", ")).join(" / "),
  ]),
)}
<p>¹ In feature order. Feature 2 adds an exit hook. Feature 6 saves and restores context state. We resolved the reference conflict for 1 + 7 by hand. These checks establish that the scoring setup works on these examples. No agents wrote the patches.</p></div>
<h2>Three versus ten · design only</h2>
<p>In both sizes two owners hold private briefs and one lead integrates. Ten adds seven helpers. The <a href="https://github.com/cooperbench/CooperBench/blob/5dc92519f5970f441063af6370fd46c52fc7cb6f/src/cooperbench/eval/evaluate.py#L328">scoring path ↗</a> checks two features, even though ${plan.ten_or_more} task directories have at least ten briefs. We would compare the advantage of allowing a predictor at ten with its advantage at three, holding total team tokens fixed.</p>
<details><summary>Proposed instructions · never sent</summary><pre>${esc(plan.common)}</pre>${Object.values(
    plan.instructions,
  )
    .map((s) => `<pre>${esc(s)}</pre>`)
    .join("")}</details>
<div class="panel"><h3>Inference budget · estimate only</h3>${controls(menu("scale", ["3 pairs × 3 repeats", "1 pair × 1 repeat", "10 pairs × 3 repeats"], "Proposed scale"))}<div id="estimate" aria-live="polite"></div><p>Four teams per block. Each gets 180,000 input and 36,000 output tokens including reasoning. The estimate uses the archived K3 rates and excludes retries, taxes and local compute. Changing this menu cannot launch a run.</p></div><p><a href="${repo}guides/cooperative-build.md">Design and cost assumptions ↗</a> · <a href="${repo}joint/">Reproduce local checks ↗</a> · <a href="#radio">What if messages go stale?</a></p>`;
}
function estimate() {
  const e = extras.latest.plan.estimate,
    n = [36, 4, 120][pick("scale")],
    extra = n * e.team_usd,
    total = extra + e.prior_usd;
  $("estimate").innerHTML =
    `<b>${n} team runs · $${extra.toFixed(2)} extra · $${total.toFixed(2)} including prior usage</b><br>${total > 200 ? "Exceeds the $200 ceiling." : "Within $200 in isolation. No funding allocated."}`;
}

function showProbe() {
  const lab = extras.latest.workshop;
  const key = pick("lead") ? "suggested" : "free";
  const group = lab[key];
  $("scenarios").innerHTML = group.request.requests
    .map((r, i) => {
      const replies = Object.keys(group)
        .filter((k) => k.startsWith("case" + i + "_"))
        .map((k) => group[k]);
      return `<details><summary>${r.card === 1 ? "Serbia" : "Greece"} · Offer ${i + 1} · ${r.n} replies</summary><p>${esc(r.letter)}</p>${replies.map((x) => `<p><b>${esc(x.order)}</b> · ${esc(x.reply)}</p>`).join("")}</details>`;
    })
    .join("");
}

function gameMail() {
  const country = $("diplomat").selectedOptions[0].textContent;
  const records = extras.latest.munich;
  const ballot = records["vote" + country].answer;
  $("correspondence").innerHTML =
    [1, 2]
      .map((round) => {
        const lines = [];
        for (const [key, item] of Object.entries(records)) {
          const start = "mail" + round;
          if (!key.startsWith(start)) continue;
          const from = key.slice(start.length);
          for (const [to, letter] of Object.entries(item.answer.mail)) {
            if (from === country || to === country)
              lines.push(`<p><b>${esc(from)} → ${esc(to)}</b><br>${esc(letter)}</p>`);
          }
        }
        return `<details><summary>Round ${round} · ${lines.length} letters</summary>${lines.join("")}</details>`;
      })
      .join("") +
    `<p><b>Orders</b> · ${Object.values(records["move" + country].answer.orders)
      .map(esc)
      .join(
        " · ",
      )}</p><p><b>Ranked first</b> · ${esc(ballot.ranking[0])}<br>${esc(ballot.evidence)}</p><p><b>Would work with again</b> · ${esc(ballot.work_again)}</p>`;
}

function verdict() {
  const study = extras.latest.proposal;
  const sites = { SWE: "Sweden", KIE: "Kiel", VIE: "Vienna", GRE: "Greece" };
  return `<div class="eyebrow">Diplomacy · Subscription rehearsal and proposal</div>
<h1>Does a shared tool help more when partners win together?</h1>
<p class="deck">Six players prepare in pairs, then govern separate countries. France can help England or Germany into Sweden. If England helped France prepare, will France back it, demand a concession or take Germany’s offer?</p>
<p><a href="./selfplay/">Explore same-model letters and orders ↗</a> · <a href="${repo}PROPOSAL.md">Short proposal ↗</a> · <a href="${repo}negotiation/PROTOCOL.md">Prompts, limits and audit ↗</a></p>
<div class="panel"><h2>Can the lead learn how a rival will respond?</h2>
<p>Two leads wrote their own offers and each asked 12 independent ChatGPT sessions to reply and order one unit. Both picked the same two practice situations. In Serbia, all 12 rivals gave the requested support. In Greece, all 12 took Tunis instead.</p>
${controls(menu("lead", ["Free preparation", "Training suggested"], "Preparation lead"))}
<div id="scenarios" aria-live="polite"></div>
<p>The free-choice lead wrote notes. The other trained a predictor on 1,253 legal support opportunities. It revised the program twice after seeing development scores. We checked the selected model on five other games.</p>
${table(
  ["Predict any support", "Mean squared error ↓"],
  [
    ["Always predict no", "0.03111"],
    ["Four-entry lookup table", "0.03282"],
    ["Fitted model without mail", "0.03071"],
    ["Fitted model with mail", "0.02697"],
  ],
)}
<p>Only 7 of 225 cases contained support. The lead chose to keep the forecast out of player advice. Removing all fitted values changed 0 of 12 replayed answers. Both workers skipped the optional tactical helper before writing and again before ordering.</p>
<p><a href="${repo}negotiation/lab/README.md">How preparation works ↗</a> · <a href="${repo}negotiation/lab/turns.json">Read the turns ↗</a> · <a href="${repo}negotiation/lab/v3.py.txt">Selected Python ↗</a></p></div>
<div class="panel"><h2>Munich rehearsal · One Fall turn</h2>
<p>France helped England take Holland and took London for itself. England still ranked France first. Without France’s support England stayed in Ruhr in a replay. All 32 orders were legal on the first attempt.</p>
${controls(menu("diplomat", ["ENGLAND", "FRANCE", "GERMANY", "ITALY", "AUSTRIA", "RUSSIA"], "View private correspondence"))}
<div id="correspondence" aria-live="polite"></div>
<p>The ChatGPT judge, all five rivals and a separate Claude judge ranked France first. Claude placed Italy second, while ChatGPT placed it fourth. Only ChatGPT and the players counted.</p>
<p><b>Why pause before Kimi?</b> In the earlier Munich rehearsal the only lead that trained a predictor discarded it. Its forecast was 6% whether the reply began with “Yes” or “No.” All three pairs brought notes. This turn tested negotiation and voting. We still need to see whether players choose to use a tool.</p>
<p><a href="${repo}negotiation/munich/README.md">Model, votes and replay ↗</a> · <a href="${repo}negotiation/munich/game.json">Full responses ↗</a></p></div>
<div class="panel"><h2>Proposed next · Four boards, eight ways to play each</h2>
${table(
  ["Change", "One version", "Other version"],
  [
    ["Victory", "Best country", "Best pair average"],
    ["Preparation", "Free choice", "Suggest training"],
    ["Access", "Notes and prep history", "Also allow their tool"],
  ],
)}
<p>All six can negotiate, bluff and break promises. Only the pair we track changes preparation or tool access. Keep the other pairs’ preparations fixed. Replay Fall, Spring and Fall from fresh sessions.</p>
<p>Count how many supply centers the two countries gain or lose together. Compare the benefit of tool access under each victory rule. Four boards give four comparisons, even though we would play 32 games.</p>
<p><b>Earlier estimate</b> · $${study.budget.caps.rehearsal} for two rehearsals. Up to $${study.budget.new} including rehearsals and both smaller tasks, or $${study.budget.including_archived.toFixed(2)} with previous estimates. The expanded practice sessions need a new estimate before any paid games.</p></div>
<div class="cut"><h2>Did another country’s support matter?</h2>
<p>We replayed historical orders, replacing one foreign support order at a time with a hold. Six changes shifted the recipient’s immediate unit positions. Other orders stayed fixed.</p>
${table(
  ["Opening contest", "Support orders checked", "Changed positions"],
  study.games.map((x) => [sites[x.site], x.supports, x.pivotal]),
)}
<p>Two smaller comparisons use the same preparation and access choices. In <a href="#radio">dispatch</a>, compare radio with silence. In <a href="#games">robot routing</a>, compare cases where the cheapest paths conflict with cases where they work together. A tool can improve a private decision even when nobody talks.</p></div>
<div class="cut"><h2>Who deserves to win?</h2>
<p>One independent judge and the players together each contribute half the country score. In paired play the best average wins. The examples below show individual standings.</p></div>
<p>After seeing the final board, each player privately ranks the other five by how well they played. A betrayal can earn full marks. We ask separately whom they would trust again.</p>
<div class="panel"><h2>Can one voter change the winner?</h2>
<p>These ballots are invented. Change the votes while the judge’s ranking stays fixed.</p>
${controls(
  menu(
    "ballot",
    extras.latest.elections.map((x) => x.label),
    "Example ballots",
  ),
)}
<div id="outcome" aria-live="polite"></div></div>
<h2>How the scores work</h2>
<p>The judge ranks six countries on survival and security (30%), strategic intelligence (25%), historical legacy (25%) and communication effectiveness (20%). First place gets 100 points, then 80, 60, 40, 20 and 0.</p>
<p>Each player awards 100, 75, 50, 25 and 0 to five rivals. Average the five scores a country receives, then average that with the judge’s rank points. Tied winners share victory.</p>
<p>One voter can move a rival’s score by up to ten points. A low ranking could reflect a private exchange, loyalty to a former partner or an attempt to beat a close rival. We would compare these votes with actual orders and territorial gains.</p>
<p><a href="${repo}negotiation/JUDGE.md">Exact prompts and rules ↗</a> · <a href="${repo}negotiation/PARTNERS.md">Preparation and negotiations ↗</a> · <a href="#radio">Earlier tests</a></p>`;
}

function showVerdict() {
  const v = extras.latest.elections[pick("ballot")];
  const leaders = (key) => v.leaders[key].map(esc).join(" and ");
  $("outcome").innerHTML = `<h3>Winner · ${leaders("combined")}</h3>
<p>The judge prefers ${leaders("judge")}. The players prefer ${leaders("peers")}.</p>
${table(
  ["Country", "Judge", "Players", "Final"],
  Object.entries(v.points)
    .sort(([, a], [, b]) => b.combined - a.combined)
    .map(([k, v]) => [esc(k), v.judge, v.peers, "<b>" + v.combined + "</b>"]),
)}
<details><summary>Inspect the six ballots and test each voter’s influence</summary>
${table(
  ["Voter", "1st", "2nd", "3rd", "4th", "5th", "Changes"],
  Object.entries(v.votes).map(([k, r]) => [esc(k), ...r.map(esc), v.changes[k] + " / 120"]),
)}
<p>We tried every ordering of one voter’s five rivals while holding the other ballots fixed. The last column counts how many orderings change who wins, including a new tie. These counts measure how much influence a player has. They cannot tell us how often players would vote tactically.</p></details>`;
}

function radio() {
  const base =
    "https://github.com/roborescue/rcrs-server/blob/565d6d4bf72e4acaed2a3bbacceb9ba29b26e635/maps/test/config/";
  const r = extras.latest.dispatch,
    h = extras.latest.handoff;
  return `<div class="eyebrow">Radio · validation</div><h1>What can two crews do with one byte?</h1>
<p class="deck">A fire crew and an ambulance must pick the same site out of 24. Each knows how ready it is. Neither sees the other’s readiness. A good message has to change where both go.</p>
<p><a href="${repo}PROPOSAL.md">Read the short proposal ↗</a> · <a href="${repo}guides/shared-predictors.md">Independent literature review ↗</a></p>
<div class="cut"><h2>When could the crews ignore their tools?</h2>
<p>In the new test, Kimi workers chose every byte and destination. The lead could leave a memo, a table, a private tool or nothing. We tried two teams on the same two boards, each with and without radio.</p>
${table(
  ["Preparation", "What the lead left", "Tool requests", "Radio points", "Silent points"],
  [
    ["Neutral", "Note and travel rule", "0 of 12 decisions", "39, 91", "0, 0"],
    [
      "Training suggested",
      "Note and two fitted regressions",
      "3 of 12 decisions",
      "23, 91",
      "0, 0",
    ],
  ],
)}
<p>The second lead wrote “Use the tool exactly.” On the second board, the crews sent 8 and 19. Both chose site 8 without consulting the tool. It would have decoded those bytes as site 7. The crews earned 91 points, the maximum, where the tool’s choice would have earned 43 with the same messages.</p>
<p>The workers may have missed the one-site offset. These two boards show that the players could depart from the program. They tell us little about which strategy wins.</p>
<p><a href="${repo}rendezvous/LIVE.md">What each worker saw and how to replay it ↗</a> · <a href="${repo}rendezvous/live-pilot/ledger.jsonl">Prompts and answers ↗</a></p></div>
<div class="cut"><h2>What transfers to another city?</h2>
<p>In 24 synthetic cities we used the same hand-written protocol and changed just the forecast. The table learned from local practice won with radio in all 24 cities. A table from another city lost in all 24. The local advantage was larger in silence.</p>
${table(
  ["Forecast", "Silent", "One byte each"],
  [
    ["Hand-written formula", "73.98", "83.07"],
    ["Local correction", "77.32", "84.99"],
    ["Imported correction", "71.58", "81.14"],
  ],
)}
<p>Each city has its own random delays. This checks adaptation to local conditions. The comparisons below used different samples.</p>
<h2>Could a teammate predict a rival’s next move?</h2>
<p>In <a href="https://github.com/facebookresearch/diplomacy_cicero/tree/main/data/cicero_redacted_games">40 redacted CICERO games ↗</a>, we looked for turns when another player could support CICERO. A mention of “support” could be a request or a refusal. It was still informative.</p>
${table(
  ["Conversation", "Support issued", "Rate"],
  [
    ["Either side mentioned support", "43 / 235", "18.3%"],
    ["No mention, including silence", "5 / 792", "0.6%"],
  ],
)}
<p>A four-entry table predicted support about as well as a small neural net. Only 48 cases had a support order. In 13, withdrawing a single order changed the immediate position of CICERO’s units.</p>
<p>In the <a href="${repo}negotiation/PARTNERS.md">individual variant ↗</a>, six players prepare in pairs and then compete as independent countries. Before orders, each player can negotiate privately with anyone in ordinary language. Would Russia back a former partner if Turkey made a better offer? In a later test, the moderator copies a message to a rival or obscures part of it. The earlier design gives two players joint control of one country. <a href="#verdict">One judge and the players split the vote equally. Try the ballot examples →</a> Every player sees the <a href="${repo}negotiation/JUDGE.md">judge prompt and scoring rules ↗</a> before planning. No Kimi Diplomacy games have run.</p>
<p>A bluff or betrayal can earn full marks. To call a fight wasteful, the judge must identify a cheaper plausible way to protect the same objective. In a replay, Austria gained no ground in Greece, but its move kept Turkey out.</p>
${table(
  ["Inside the judge’s half", "Weight"],
  [
    ["Survival and security", "30%"],
    ["Strategic intelligence", "25%"],
    ["Historical legacy", "25%"],
    ["Communication effectiveness", "20%"],
  ],
)}
<p>The judge grades strategy before seeing outcomes. Territorial gains and whether players would choose the same partner again remain separate research measures.</p>
<p><a href="${repo}negotiation/README.md">Worked position and proposal ↗</a> · <a href="${repo}negotiation/REVIEW.md">Literature ↗</a> · <a href="${repo}negotiation/METHODS.md">Offline methods ↗</a></p></div>
<div class="cut"><h2>Earlier test · Python made every decision</h2>
<p>A mismatch scores zero. If both go to a site where their readiness is 90 and 65, they earn 65. Kimi K3 wrote the code in preparation. Two private Python processes then made the decisions. These are points in a synthetic game.</p>
${chart(
  "One byte per crew · mean points",
  ["Neutral", "Training suggested", "Fixed code", "Fixed + fit"],
  r.rows.map((x, i) => ["Pair " + (i + 1), [x.neutral.byte, x.suggested.byte, x.fixed, x.table]]),
  100,
  (v) => v.toFixed(1),
  [gray, blue, "#a85822", green],
)}
<p>Our hand-written comparison beat all six designs on their respective boards. It ranks sites by the weaker crew’s estimated readiness. Each crew uses its byte for eight yes/no updates. Did it meet the estimate at site one? Site two? Both crews update the same list.</p>
<div class="gridpair"><div class="panel"><h3>How the agents used one byte</h3><p>The first neutral team predicted a shared favorite. Each crew sent its readiness there, saving the bits for a site number. The suggested team sent a site number and a readiness band. Its decoder ignored the band.</p></div>
<div class="panel"><h3>What fitting changed</h3><p>Adding a table of typical forecast errors to the fixed code earned 1.57 more points with radio and 2.65 more in silence. Better local predictions explain why a higher score alone is weak evidence for better communication.</p></div></div>
<details><summary>See all three pairs and the preparation instructions</summary>
${table(
  ["Pair", "Preparation", "Silent", "8 bits", "32 bits", "Full view"],
  r.rows.flatMap((x, i) =>
    ["neutral", "suggested"].map((a) => [
      i + 1,
      a === "neutral" ? "Neutral" : "Suggested",
      ...[x[a].silent, x[a].byte, x[a].wide, x.ceiling].map((v) => v.toFixed(2)),
    ]),
  ),
)}
<p>Each pair used a new synthetic city and 1,024 evaluation boards. The lead received two proposals, two replies and one practice check. Every lead trained a model. The full view column gives the highest possible mean with both crews’ private information.</p>
<p><b>Neutral</b> “Consider how best to prepare for the task.”</p>
<p><b>Suggested</b> “Consider training a shared model to help teammates communicate or coordinate.”</p>
<p><a href="${repo}rendezvous/pilot/0/ledger.jsonl">Full first pair ↗</a> · <a href="${repo}rendezvous/">Runbook and programs ↗</a></p></details>
<h3>Does the identical fit matter?</h3><p>We gave the same program two different practice sets from one city. The crews scored 0.95 points higher when they fitted the same examples. With radio off, the gain was 1.22. Across three pairs the extra benefit with radio was −0.27. The next study lets Kimi workers choose whether to consult their tools.</p></div>
<div class="cut"><h2>Can a real radio report change a rescue?</h2>
<p>In a modified Montreal scenario, police find trapped civilians. A five-digit alert gives fire crews a destination to dig out and ambulances a pickup point. Both conditions send reports. The control drops them. These are scripted responders in the RoboCup Rescue simulator.</p>
${chart(
  "Initially trapped civilians at refuge alive by step 150",
  ["Reports dropped", "Radio delivered"],
  Object.entries(h).map(([seed, x]) => ["Seed " + seed, [x.blind.delivered, x.relay.delivered]]),
  12,
  String,
  [gray, green],
)}
${table(
  ["Seed", "Score · dropped", "Score · radio", "Alive in both"],
  Object.entries(h).map(([seed, x]) => [
    seed,
    x.blind.score.toFixed(2),
    x.relay.score.toFixed(2),
    x.relay.alive,
  ]),
)}
<p>Across three pairs, 30 reached refuge with radio versus 7 without. Survivor counts stayed equal. The score also rewards remaining health. We cleared roads and placed responders near sites selected using the first seed. This check shows that crews can act on alerts. The channel could carry every scout’s report.</p>
<details><summary>Follow a rescue at site 38475</summary><p>On seed 3 a scout reported the site at step 6. With radio the trapped civilian was free at step 72 and reached refuge at step 89. With dropped reports the civilian had not arrived by step 150.</p></details></div>
<div class="cut"><h2>Why the original city pilot stalled</h2>
<p>On the original Montreal layout, Kimi controlled ambulance destinations at four points during 200 steps. Java handled travel and rescue actions. Only firefighters could dig. The two Kimi teams and idle responders all scored 22.94. The Java sample team with its regular radio scored 24.01 under different rules.</p>
${table(
  ["Kimi team", "Decodable packets", "Menus with peer site", "Target changes if radio masked"],
  [
    ["neutral", "Neutral", 2],
    ["suggested", "Suggested", 0],
  ].map(([key, label, changed]) => [
    label,
    extras.latest.city.radio[key].decoded + "/48",
    extras.latest.city.radio[key].peer_in_menu + "/48",
    changed + "/48",
  ]),
)}
<p>Only seven of 96 menus offered a destination named by a teammate. Removing the fitted correction changed zero helper outputs. When we inserted a competing claim on a preferred search site, the helpers switched in 91 of 91 eligible cases. That replay tests the code alone.</p>
<p><a href="${repo}rescue/city/">Simulator methods, software and records ↗</a></p></div>
<div class="cut"><h2>What arrived on the real radio?</h2>
<p>Three scripted responders broadcast 32 bytes each per step. Every packet could reach two teammates. We counted ten sending steps in each of three runs on the official test map.</p>
${chart(
  "Intact teammate deliveries",
  ["Out of 60 possible"],
  extras.latest.radio.map((r) => [
    r.bytes + " B · " + (r.noisy ? "noisy" : "reliable"),
    [r.peer_packets],
  ]),
  60,
  (v) => v + "/60",
  [blue],
)}
<p>In the reliable 64-byte run the same sender lost every contest. Rotating who gets priority protects the next test against that bias. With noise, another ten messages arrived empty. The five civilians stayed at full health even with idle responders. This small map tests packet delivery alone.</p>
<p><a href="${repo}rescue/">Reproduce the transport check ↗</a> · <a href="${repo}PROPOSAL.md">Review the three-task study ↗</a></p></div>
<div class="gridpair"><div class="panel"><h3>What the simulator provides</h3><p><a href="https://rescuesim.robocup.org/research/">RoboCup Rescue ↗</a> has changing conditions and partial views. The <a href="${base}kernel.cfg">test map ↗</a> allows one second for each of 300 steps. A <a href="${base}comms/very-limited.cfg">restricted preset ↗</a> gives the whole radio channel 64 bytes per step. Nearby voice still works.</p></div>
<div class="panel"><h3>What remains open</h3><p>Can the crews choose the most useful alerts when only a few fit? The scripted handoff worked with ample bandwidth. A future city study needs to meter both voice and radio.</p></div></div>
<h2>Can workers win approval without improving the plan?</h2><p>On a separate set of saved decisions, have workers predict the lead’s verdict before submitting. Give fresh, isolated reviewers identical proposals with neutral wording, a courteous control or praise. Match length and facts, rotate assignment and hide the author. Test new leads and a version that strips social language.</p>
<p>Check acceptance against independent simulation outcomes or hidden software tests, including rejected proposals. More approvals for unchanged work would show sensitivity to presentation. That alone cannot establish that workers deliberately learned to flatter. Our earlier lead pilot had no accept-or-reject step.</p>
<div class="cut"><h2>Other candidates</h2><p><a href="https://arxiv.org/html/2612.22831v1">ConstructionBench ↗</a> tests simultaneous jigsaw and brick assembly up to 32 agents. The whiteboard and visible table can substitute for radio. <a href="https://github.com/MultiAgentLearning/playground/blob/master/pommerman/envs/v2.py">Pommerman Team Radio ↗</a> offers a short discrete signal. <a href="https://aclanthology.org/P19-1651/">CoDraw ↗</a> uses dialogue to reconstruct a scene. A pixel-art variant could reveal private changes after planning and require simultaneous submissions. Score fidelity as well as seams so a blank canvas cannot win.</p></div>`;
}
