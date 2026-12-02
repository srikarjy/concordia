# Visualization system and research rationale

Concordia uses precise statistical and provenance visualizations, generated from typed evidence. Do not use a generative image model to produce scientific charts. Vega-Lite is primary because chart specs can be saved and reproduced; use static SVG/PNG export via Vega renderer. The API supplies authorized aggregates and chart metadata, never concealed unfiltered data for browser-side masking.

| Stage | Visualization | Scientific purpose | Required annotation |
|---|---|---|---|
| Intake | missingness bar chart and group-by-field heatmap | show incompleteness pattern | denominator, unknown vs absent, missing definition |
| QC | check matrix and warning table | identify inconsistencies | severity, rule/version, evidence ID |
| Analysis | dot/interval plot, grouped bar when appropriate | compare observed summaries | units, denominator, interval definition, limitations |
| Credibility | findings by category; aligned comparisons | see why result is limited | warning descriptions, no composite truth score |
| Provenance | small DAG/path explorer | trace artifact to input and plan | version, digest, source, run ID |
| Evaluation | precision/recall table, failure-category bars, runtime boxplot | benchmark method performance | test split, sample count, hardware, uncertainty |

Chart contract: `chart_id`, `schema_version`, `evidence_ids`, `chart_type`, authorized `data_ref` or bounded values, encoding constraints, axis titles/units, uncertainty label, missingness explanation, accessible text, raw table ref. Generate specs from reviewed templates rather than arbitrary user/LLM-generated JavaScript. Validate chart types and encoding, disallow external URL data, never flatten missing to zero. Render deterministic chart templates; record Vega-Lite version and chart spec digest. Report numeric source separately with suitable precision. Colorblind-safe palette, visible text distinctions, consistent scales when comparability is meaningful, and no misleading 3D plots.

## Views to implement first

1. Dataset quality dashboard: eligible status, total cohort rows, missing field distribution and warning table.
2. Observed summaries: dot plot with interval when estimable; explicit `not estimable` marker otherwise; linked table.
3. Evidence inspector: click an allowed plotted item → authorized evidence row → result artifact → run manifest → source manifest.
4. Exportable report: same chart specification and table as UI; add caption with methodology and limits.

## Recent research grounding

- Ruddle (2026), [A visual analytic method to investigate patterns and structures of missing data](https://doi.org/10.1371/journal.pone.0355400), PLOS ONE: distinguishes patterns and structure of missing data and describes visual approaches. This motivates field-by-group missingness views; the paper already covers missingness visualization, so do not claim the chart itself is novel. Its [vizdataquality repository](https://github.com/royruddle/vizdataquality) is a useful comparator.
- The design borrows general principles of transparent uncertainty and reproducibility; it is not a clinical prediction-model reporting system. Treat reporting guidance as inspiration, not proof that the workbench is validated.

## Acceptance tests

Snapshot and schema-test charts, compare plotted values to evidence rows, verify small-group suppression, nulls and units, inspect SVG accessibility, test high-density labels and zoom. The LLM cannot change a chart's data, axes, uncertainty or caption facts. Human interpretation and the actual result table are authoritative.
