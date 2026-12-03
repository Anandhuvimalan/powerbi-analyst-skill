# Four-stage analysis: descriptive → diagnostic → predictive → prescriptive

Every analytical deliverable moves through four stages, in order. Each stage
builds on the evidence of the previous one. Do the work on the actual data
(aggregates, comparisons, decompositions), not from column names alone, and
record it in `analysis_brief.analytics`. The report and the final answer must
carry the **diagnostic detail and prescriptive recommendations as written text**,
not only as charts.

| Stage | Question | Output |
|---|---|---|
| Descriptive | What happened? | Headline metrics, trends, distributions, composition |
| Diagnostic | Why did it happen? | Drivers, root causes, anomalies, written explanation with evidence |
| Predictive | What is likely to happen? | Forecast/projection with method, horizon, range and assumptions, or a stated reason it is not supportable |
| Prescriptive | What should we do? | Prioritized, owned, measurable actions tied to diagnostic findings |

Do not skip a stage silently. If the data cannot support a stage (for example no
date history for a forecast), say so in that stage with the reason and what data
would be needed. That is a valid, honest result.

## 1. Descriptive — what happened

Establish the factual baseline before explaining anything.

- Compute the headline measures the decisions depend on (totals, rates,
  averages, counts of distinct entities), using ratios of totals rather than
  averages of stored ratios.
- Describe the shape over time (direction, growth rate, seasonality, last
  period vs. prior period / same period last year) when a real date exists.
- Describe composition and concentration: top contributors, share of total,
  Pareto (e.g. "top 20% of products produce 64% of revenue").
- Describe distributions and spread: median vs. mean, range, outliers,
  segments that sit far from the rest.
- State values with their period and filter scope ("FY2025, all regions").

Power BI patterns: KPI/card visuals with comparison to prior period, line or
column trend, ranked bar, matrix with conditional formatting, histogram-style
binned column. Typical DAX: `CALCULATE` with `DATEADD`/`SAMEPERIODLASTYEAR`,
`DIVIDE`, `RANKX`, running share via `ALLSELECTED`.

## 2. Diagnostic — why it happened

Explain the descriptive results. This stage must produce **written detail**:
each diagnostic finding is a short paragraph a business reader can act on.

Methods (use what fits the data):

- **Decomposition / variance bridge**: split a change into contributions by
  dimension (region, product, channel), or into price × volume × mix effects
  when price and quantity both exist.
- **Segmentation and comparison**: compare the metric across segments; find
  where the gap is concentrated, not just that a gap exists.
- **Drill-down**: follow the largest contributor through the hierarchy until
  the cause is specific ("the decline is South region, product line B,
  online channel, from March").
- **Correlation / co-movement**: check whether two measures move together
  across periods or segments. State it as association, never as proven cause.
- **Anomaly detection**: identify periods or entities outside the normal range
  (e.g. beyond ±2 standard deviations or the IQR fences) and explain them.
- **Data-quality check**: rule out that the pattern is an artifact of nulls,
  duplicates, late-arriving data or a definition change.

Each diagnostic finding records:

- `id` (e.g. `D1`) so recommendations can cite it.
- `question` it answers ("Why did margin fall in Q3?").
- `detail`: the written explanation — what moved, by how much, where it is
  concentrated, the comparison basis, and what was ruled out. Include numbers.
- `drivers`: the specific factors identified.
- `method` used.
- `evidence`: exact source `table`/`column` references.
- `confidence`: `high` (consistent, large, checked against data quality),
  `medium` (consistent but limited history or sample), `low` (suggestive only).
- `caveats`: what could change the conclusion.

Power BI patterns: Decomposition Tree, Key Influencers (when a target outcome
and enough rows exist), waterfall for a real additive bridge, scatter for
co-movement, line with anomaly detection, drillthrough page for an entity.
Typical DAX: contribution `[Delta] = [Current] - [Prior]` per member, mix and
rate effects, `ISINSCOPE` for hierarchy-aware explanations.

Example `detail`:

> Gross margin fell from 38.2% to 33.9% between Q2 and Q3. 71% of the decline
> comes from the South region, where discount rate rose from 6% to 14% on
> product line B while volume grew only 3%. Other regions held margin within
> ±0.5 pt. Null and duplicate checks on `Sales.Discount` show no data issue.

## 3. Predictive — what is likely to happen

Project forward only when the data supports it.

Requirements before forecasting:

- A genuine date column and enough history: at least two full seasonal
  cycles for seasonal patterns (for example 24 months for monthly
  seasonality), otherwise a short-horizon trend only.
- A stable definition of the metric across the history.
- No known structural break that invalidates the past as a guide, or state it.

Methods (choose the simplest that fits):

- Power BI **Analytics pane forecast** on a line chart (exponential
  smoothing with seasonality and a confidence band). Good default for one
  series.
- **Trend line / linear regression** in DAX (`LINESTX`) for steady trends.
- **Moving average or run-rate** projection for short horizons.
- **What-if parameters** for scenario projection ("if discount returns to 6%,
  margin is projected at 37%").
- Model-based scoring (Python/R visual, Azure ML, AutoML) only when the
  environment supports it and the user wants it.

Each predictive output records the metric, the horizon, the projected value
and a range (confidence interval or scenario low/high), the method, and the
assumptions. Present forecasts as ranges, never as certain values. Hold out
recent periods to sanity-check the method when history allows, and report the
error (e.g. MAPE) if you measured it.

If prediction is not supportable, set `status: "not_supported"` with the
`reason` (for example "only 5 months of history; no seasonality can be
estimated") and what data would enable it.

## 4. Prescriptive — what should we do

Turn diagnostic findings and predictions into **written, actionable
recommendations**. This is text, not a chart.

Each recommendation records:

- `action`: a specific, doable step ("Cap online discounts on product line B
  in South at 8%"), not a generic statement ("improve margin").
- `rationale`: why, citing the diagnostic numbers.
- `based_on`: the diagnostic finding IDs (and `predictive` if a forecast
  drives it).
- `expected_impact`: estimated, quantified where possible, with how it was
  estimated ("≈ +2.6 pt margin in South, from restoring Q2 discount levels").
- `priority`: `high` / `medium` / `low`, from impact × urgency × effort.
- `owner`: the role that should act (if known or reasonably inferred).
- `kpi_to_monitor`: the measure in the report that will show whether it worked.
- `confidence` and `risks`: what could make it fail or have side effects.

Rules:

- Every recommendation must trace to at least one diagnostic finding.
- Do not invent targets, budgets, costs or causal effects the data does not
  contain. When impact depends on an assumption, state the assumption.
- Rank recommendations; lead with the few that matter most (3–5 is typical).
- Where useful, back them with a what-if parameter or scenario page so the
  reader can test the effect.

## Putting the stages in the report

- Map each report page to the stage(s) it serves (`analysis_brief.pages[].stages`).
  A compact report may cover several stages on one page; a larger one may give
  each stage its own page. Cover all four stages across the report (the
  predictive stage may be a text explanation of why no forecast is shown).
- Pages that serve the **diagnostic** or **prescriptive** stage must contain a
  narrative `textbox` with the written findings or recommendations. Keep it
  short and specific: headline sentence, two to four supporting lines with
  numbers, and the recommended action. Style it as part of the design system.
- For text that should follow slicers, use a DAX measure that builds the
  sentence (dynamic narrative) or the Smart Narrative visual, and bind it to a
  card or textbox. Static text must state its period and scope.
- Put the full diagnostic detail and recommendations in the delivered summary
  as well (the executor writes `analysis-report.md` from the brief).

## Writing standard

- Lead with the conclusion, then the evidence: "Margin fell 4.3 pt, mainly in
  South (71% of the decline), driven by deeper discounts on product line B."
- Use exact numbers, periods and comparison bases.
- Separate observation, explanation and recommendation.
- Label association vs. cause, and state confidence.
- Plain business language; no unexplained jargon.
