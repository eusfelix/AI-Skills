---
name: knowledge-catalog-discovery
description: "Find the owner, schema, aspects and relationships of a dataset or table in Google Cloud Dataplex using read-only metadata. „Cine deține tabelul din catalogul de date?” Check project and region when results are empty. Skip web research and agent skill catalogs."
---

# Knowledge Catalog discovery

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

For a matching case, see [Prove the row grain before recommending a join](references/advanced.md).

**An empty search may be a visibility boundary.** Verify catalog environment, location, resource type and caller visibility with a known, permitted reference entry. Repeat one filter at a time. If the reference disappears too, report the exact coverage gap. If it survives, distinguish an absent catalog entry from missing source data. Avoid broadening access or reading table rows to settle a metadata question.

Check Node.js 22+ and the Google Cloud CLI (`gcloud`) before a live lookup. The scripts use only the Node standard library and download nothing. If either program is missing, follow the missing dependency rule in `safe-mode`.

## Resolve ambiguous asset names

Start with the exact business question and allowed project. Preserve the full resource name at each step. If two datasets both have an orders entry, compare their environment, owner, location, grain, schema, lineage and metadata timestamps. Rank by intended use. A newer staging entry may be less suitable than a documented production dataset.

For a request such as “Which table supplies monthly net revenue?”, check currency, time grain, refunds, tax definition and the documented downstream consumer. Show each supporting field and mark missing definitions. If the returned metadata cannot distinguish candidates, ask for the relevant environment or owner. Validate identity before recommending a resource. Keep dry-run output local when queries contain private terms.

## Safe mode for sensitive decisions

Use `safe-mode` alongside this skill to respect the user's selected Safe Mode or Automatic Mode for the session. Follow applicable runtime permissions and verify technical outcomes.

Answer with evidence from catalog resources and distinguish metadata from actual table contents. This skill provides four read-only scripts that call the [Dataplex REST API](https://docs.cloud.google.com/dataplex/docs/reference/rest) directly. Existing Google Cloud authentication must already be usable.

## Required expert team

For every top-level invocation, use a catalog/query specialist and an independent metadata-provenance/result verifier, with the primary agent as manager and sole executor. Read and follow [references/expert-team.md](references/expert-team.md) before planning the work. Reuse one team across related skills and follow-ups; an assigned child reviewer must not recursively spawn a team. Disclose unavailable delegation rather than claiming an independent review.

## Choose the smallest useful request

| User needs | Script | Start with |
|---|---|---|
| Find a table, dataset or view | `search_entries.js` | A specific query, known scope and `pageSize: 5` |
| Inspect one known asset | `lookup_entry.js` | The full Entry name from a result, default `view: 2` |
| Understand asset relationships | `lookup_context.js` | Up to 10 Entry names grouped by location |
| Find a metadata schema | `search_aspect_types.js` | The aspect's business term or name |

Reuse exact resource names returned by the catalog. Do not construct an Entry name from a display name or assume that the user's current cloud project is the intended scope. Ask for scope only when ambiguity materially affects the answer; a narrow initial search can often resolve it.

## Invoke on Windows, Linux or macOS

From your task directory save this UTF-8 JSON as `work/catalog-params.json`.

```json
{"query":"type:table (name:books OR fiction)","scope":"projects/PROJECT_ID","pageSize":5}
```

In PowerShell, Bash or zsh, start with the dry run. Run the second command only for an authorized lookup.

```text
node "<skill_dir>/scripts/search_entries.js" '@work/catalog-params.json' --dry-run
node "<skill_dir>/scripts/search_entries.js" '@work/catalog-params.json'
```

Replace the project and workspace path with the actual values. `--stdin` is also supported. `--dry-run` validates locally without authentication or network and shows the exact request; it does not prove cloud access. The scripts read `DATAPLEX_PROJECT` for the project that requests are attributed to, also from a Claude plugin option. Without it they use the project in the search scope or entry name. Credentials come from the [existing sign-in](references/parameters.md#credentials-and-project). They do not automatically discover arbitrary `.env` files. Never print credentials or read authentication files into the response.

See [references/parameters.md](references/parameters.md) for full parameters, view meanings and lookup examples. Keep `aspectTypes` paired with `view: 3`. Split relationship lookups by location; each accepts at most 10 resources. Scripts reject unknown parameters before contacting the service.

## Search, refine, explain

1. Search with meaningful terms and known filters, limiting results. Use Dataplex search syntax rather than SQL. Combine synonyms with OR when useful.
2. Inspect plausible candidates with `lookup_entry`; names alone do not establish that an asset meets the request. Read ownership, schema, documentation and freshness fields only as returned.
3. Use relationships or aspect discovery when needed to resolve the question, rather than loading every candidate's full context.
4. If no results, loosen one restrictive term/filter at a time. After two useful refinements, report what was searched and the unresolved scope instead of endlessly broadening.

Authentication/permission errors are not empty results. On denied access, report the missing scope/permission from the diagnostic without exposing tokens. On a transient timeout, retry one narrowed read; stop on repeated failure. The default runtime limit is 120 seconds; `--timeout=60000` can shorten it. Do not change IAM or authenticate another account as a side effect.

These scripts read a single bounded result page. A `nextPageToken` in the reply means that more matches exist, and `unreachable` lists locations missing from the results. Say “the returned matches” and disclose the limit; never claim an exhaustive catalog listing. A missing aspect is not evidence that the underlying data has no such property.

Context lookups may also omit assets the current identity cannot access. An empty response does not prove that an asset does not exist. Profile statistics, sample values and quality results returned as metadata may be stale; report their timestamps when available and never present them as a fresh query you executed.

## Result contract

Give a concise comparison of relevant assets with display name, exact Entry name, project/location, useful metadata and why each matches. Link only actual URLs returned by the service. Label unknown fields and inference. Explain the search scope and result limit when they affect confidence. Do not claim to have queried rows, validated data quality or verified live pipeline health from catalog metadata alone.
