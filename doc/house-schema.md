# House schema for metric definitions

Every approved definition is MetricFlow YAML in `semantic-layer/models/`, plus the required `meta` fields below. The shape follows the principles in [What is a semantic model?](https://atlan.com/know/ai-agent/semantic-layer/what-is-a-semantic-model/) (Atlan), applied to MetricFlow instead of the Apache Ossie format. The annotated example is [templates/metric_definition.template.yml](templates/metric_definition.template.yml); it was validated with `dbt parse` and `mf validate-configs` (dbt-core 1.12.7, dbt-metricflow 0.16.0).

## Required fields

| Element | Required | Rule |
|---|---|---|
| Semantic model | `name`, `description`, `model`, `defaults.agg_time_dimension` | One per source table; `model` is a `ref()` to a dbt model over the authorized view |
| Entities | one `primary`, one `foreign` per join | The primary key must be unique, confirmed by a data check on the real table |
| Time dimension | `description` | States whether the date is calendar or fiscal |
| Measure | `description`, `agg`, `expr` | Exclusions every consumer must apply (refunds, test accounts) live in `expr`, never only in a description |
| Metric | `name`, `label`, `description`, `type` | One definition per concept; a different number needs a different named metric with its own owner |
| Metric `config.meta` | `owner`, `status`, `domain`, `formula_text`, `sources[]` | `sources[]` entries have `url`, `page_version`, `quote`; `synonyms` is optional |

`status` is `draft` in the PR and becomes `approved` when the PR is merged. `formula_text` and every `quote` must be verbatim text from the cited page version. Never declare identifier or PII columns as dimensions.

## How the readiness checks map to this repo

The article lists twelve checks (SM-01 to SM-12). Schema validity, owner approval and answer testing are separate gates.

| Check | Enforced by | Phase |
|---|---|---|
| SM-01 shared definitions, no duplicates | duplicate-metric validator; consumer agent reads only approved metrics | 2, 3 |
| SM-02 tested key | primary-key uniqueness data check | 3 |
| SM-03 joins declared | `mf validate-configs`; cardinality and fan-out checks | 2, 3 |
| SM-04 formula and exclusions | quote check, formula critic, reviewer checklist | 2 |
| SM-05 explicit time | validator requires a time dimension described as calendar or fiscal | 2 |
| SM-06 descriptions | Pydantic schema | 2 |
| SM-07 reviewed synonyms | reviewer checklist | 2 |
| SM-08 named owner | required `meta.owner`; CODEOWNERS | 2 |
| SM-09 tested on real questions | `adk eval` set approved by the metric owner, kept apart from drafting examples | 3 |
| SM-10 drift watched | page versions stored per citation; automatic re-sync is deferred | 5 |
| SM-11 access at query time | authorized views, policy tags, no identifier dimensions, minimum group size | 3 |
| SM-12 portable format | dbt writes `target/osi_document.json` (Ossie 0.1.1) | 0 |

## Things found while validating

- The semantic-layer project needs a `metricflow_time_spine` model before the first semantic model is added. Without it `dbt parse` fails. Add it with the first metric PR.
- The Ossie export carries descriptions, keys, expressions and the time flag, but not `meta`. Owner, status, sources and synonyms stay in `semantic_manifest.json`, which is where the Phase 3 `get_metric` tool reads them.
