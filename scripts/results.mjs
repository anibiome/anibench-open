// One publication table for Markdown, the website and both print pipelines.
const num = n => n.toLocaleString("en-US");
const f = (x, d = 4) => x.toFixed(d);
const signed = x => (x > 0 ? "+" : "") + f(x);
const interval = (x, fmt = signed) => "[" + fmt(x.lower_95) + ", " + fmt(x.upper_95) + "]";
const labels = { NHANES: "NHANES", iPOP: "Stanford iPOP", HMP2: "HMP2 / iHMP IBD", GSE130588: "GSE130588", GEEF: "GEEF Olink" };
const names = { mean: "fold_mean", ridge: "RidgeCV", extra_trees: "ExtraTrees", factory: "Dynamic Composite Factory", who: "WHO Intrinsic Capacity proxy",
  best_single: "Best Single Clock", flat_ridgecv: "Flat RidgeCV", no_axes: "No-Axes", fold_mean: "Fold-Mean" };
const model = k => names[k] ?? k;
const cases = { full: "full", blood: "blood only", next: "next IL-6", flare: "flare", week4: "week 4", state: "state", shift: "shift" };
const panels = { full: "full", routine_blood_only: "routine blood", random_20pct: "random 20% mask" };
const targets = { NHANES_J: "NHANES J", iPOP_Stanford_baseline: "iPOP baseline", iPOP_Stanford_longitudinal: "iPOP longitudinal" };
const metric = x => x.mse != null ? "MSE " + f(x.mse, 5) + (x.pooled_r2 == null ? "" : ", R² " + f(x.pooled_r2))
  : "AUROC " + f(x.auroc) + ", AUPRC " + f(x.auprc) + ", Brier " + f(x.brier) + ", ECE " + f(x.ece);
const join = xs => xs.join(" · ");
const entry = (id, k, x) => {
  const m = x.metrics, all = Object.keys(m).filter(k => k !== "candidate");
  return "**" + labels[id] + " " + cases[k] + ".** " + join(all.map(key => model(key) + " " + metric(m[key]))) +
    ". The paired gate failed against " + x.failed_against.map(model).join(", ") + ".";
};
const row = cells => "| " + cells.join(" | ") + " |";
export function results(v) {
  const e = v.external_replication, tr = v.tracks, a = v.calendar_audit, p = v.GSE11903;
  const lines = [], notes = [];
  const add = text => lines.push(text, "");
  add("## 5-Cohort Empirical Leaderboard + External Replication");
  add("**" + f(v.aggregate_index, 2) + " W × D per person** is the arithmetic mean of five primary indices. Each cohort contributes once. Blood masking and GEEF shift are secondary tests. **All five tracks fail** the strict gate.");
  add("Five independent human cohorts used " + v.n_splits + "-fold person-disjoint cross-validation and " + num(v.n_bootstrap) +
    " paired person-bootstrap draws for 95% intervals. Each case must beat every applicable comparator. The lower bound for equal-person baseline loss minus candidate loss must exceed zero. The gate uses MSE for regression and Brier loss for flare prediction.");
  add("The empirical index uses mean distinct observed inputs per person (W) and eligible rows per person (D). Sample sizes refer to each task. A row can represent a transition. The planning calculator estimates effective dimensions and linked visits from study cards.");
  lines.push("| Track and task | People / rows | W × D | Held-out candidate | Gate |", "|---|---:|---:|---|---|");
  for (const [id, t] of Object.entries(tr)) {
    for (const k of [t.primary, ...Object.keys(t.cases).filter(k => k !== t.primary)]) {
      const c = t.cases[k];
      lines.push(row([labels[id] + " · " + cases[k], num(c.persons) + " / " + num(c.rows), f(c.index, 2), metric(c.metrics.candidate), "**" + c.status + "**"]));
      notes.push(entry(id, k, c));
    }
  }
  lines.push("");
  const budget = tr.HMP2.cases.flare.metrics.candidate.budget;
  add("HMP2 captured **" + f(100 * budget.capture_rate, 1) + "%** of flare events (" + budget.captured + "/" + tr.HMP2.cases.flare.events +
    ") with " + budget.tests + " tests on a 25% budget. The outcome was next fecal calprotectin above 250. The paired loss intervals include zero against ExtraTrees, logistic and single.");
  add("### Zero-refit external replication");
  add("The Dynamic Composite Factory froze parameters in NHANES Cycle I (n = " + num(e.source_persons) + ") before testing a blind Cycle J (n = " +
    num(e.cohorts.NHANES_J.n_unique_persons) + "). Person overlap was zero. Only the full NHANES panel passed in this unaligned transfer analysis. The required-comparator gate across transfers **failed**.");
  lines.push("| Destination and panel | People / rows | Factory R² | Best Single R² | Flat Ridge R² | Gate |", "|---|---:|---:|---:|---:|---|");
  for (const [id, t] of Object.entries(e.cohorts)) for (const [k, x] of Object.entries(t.masks)) {
    lines.push(row([targets[id] + " · " + panels[k], num(t.n_unique_persons) + " / " + num(t.n_rows), signed(x.r2.factory),
      signed(x.r2.best_single), signed(x.r2.flat_ridgecv), "**" + x.status + "**"]));
  }
  lines.push("");
  const { full, routine_blood_only: blood } = e.cohorts.NHANES_J.masks;
  add("**Full panel R² " + signed(full.r2.factory) + "** (95% CI " + interval(full.factory_r2_ci) + "). " +
    join(Object.entries(full.paired_delta_r2).map(([k, ci]) => model(k) + " " + signed(full.r2[k]) + " (ΔR² " + signed(ci.point_estimate) + " " + interval(ci) + ")")) + ".");
  add("Routine blood exceeded the WHO proxy (" + signed(blood.r2.who) + ") and flat ridge but fell behind the best single clock. All models had negative R² at Stanford. Fold-Mean scored " +
    signed(e.cohorts.iPOP_Stanford_baseline.masks.full.r2.fold_mean) + " at baseline and " + signed(e.cohorts.iPOP_Stanford_longitudinal.masks.full.r2.fold_mean) +
    " longitudinally. Four unavailable inputs and laboratory distribution shifts motivate assay-anchored controls. The first eligible row defines transfer baseline. These transfer rows lack visit dates.");
  add("### Comparator and calendar audit");
  add("The anti-self-grading protocol requires at least five baselines per case. These include one_line, fold_mean, single, RidgeCV (logistic for flare) and ExtraTrees. Temporal tasks add carry_forward when defined. Masking hides non-blood inputs at test time and adds refitted blood_ridge and blood_trees. Point estimates below pool held-out rows.");
  for (const text of notes) add(text);
  const ip = tr.iPOP.cases.next, ad = tr.GSE130588.cases.week4.paired_bootstrap_ci.ridge;
  add("**Calendar check.** Numeric visit ordering produced " + a.reversals + " chronological reversals among " + a.matched_dated +
    " dated three-panel visits. The iPOP task used actual study days across " + a.dated_visits + " dated visits, with strictly past inputs for " +
    ip.rows + " transitions (W = " + f(ip.width, 2) + ", D = " + f(ip.depth, 2) + "). HMP2 contributed " + tr.HMP2.cases.flare.rows +
    " transitions (D = " + f(tr.HMP2.cases.flare.depth, 2) + ").");
  add("**Endpoint checks.** NHANES predicts a log albumin, HbA1c and RDW composite. GSE130588 tests 20 paired changes against 595 withheld probe changes in dupilumab-treated atopic dermatitis. The reduction in loss relative to RidgeCV was " +
    f(ad.point_estimate, 5) + " with 95% CI " + interval(ad, x => f(x, 5)) + ". GEEF estimates mean protein abundance and its shift. Simpler models winning in this small sample illustrates the risk of overfitting.");
  const week = p.mse_by_week["12"];
  add("**GSE11903 · Etanercept psoriasis trajectory · " + p.status + ".** The separate M0 gate covered " + p.n_unique_persons + " people and " + p.n_rows +
    " rows. Week-12 MSE was " + f(week.candidate) + " against RidgeCV " + f(week.ridge) + " and carry_forward " + f(week.carry_forward, 7) +
    ". Across weeks the candidate scored " + f(p.candidate_metrics.mse) + " against RidgeCV " + f(p.baseline_metrics.ridge.mse) +
    " and carry_forward " + f(p.baseline_metrics.carry_forward.mse) + ". Median person R² was negative and both paired lower bounds were nonpositive.");
  add("Precision note. Earlier summaries gave blood_trees R² 0.5989 and GEEF state R² 0.2334 after intermediate rounding, and truncated the psoriasis comparator to 0.174. Tables round directly from the receipts.");
  add("### SHA-256 provenance");
  for (const [file, hash] of Object.entries(v.receipts)) add(file + "<br>\n`" + hash + "`");
  add("Frozen parameter hash<br>\n`" + e.frozen_parameter_hash + "`");
  return lines.join("\n").trim();
}
