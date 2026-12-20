# Read progressively

Store a coherent decision, its evidence, limitations and a reproducible example together. Use unique, short headings. Do not fill the limit for its own sake. This is a sample Markdown body, without the helper-managed revision header.

````markdown
## Decision
Use transactional fixtures for the billing module.

## Constraints
- Never send real payments from tests.
- Recheck this rule if the storage engine changes.

## Example
```text
Create fixture → run isolated check → discard fixture
```

## Verification
The control passed on the reviewed release. Other versions remain unverified.
````

Provide the body as a JSON string on standard input using [the command guide](commands.md). Escape line breaks as \n inside JSON. The resulting Markdown file contains real line breaks. Keep secrets and personal information out of every section, including examples.

## Three reading levels

1. On project resumption use start. For topic searches use recall with --query. For a preview even of short notes, use --detail summary. Extracts are computed locally from the selected Markdown revision, via the regenerable index. They prioritize warnings, query matches and opening sentences. They target 300–500 characters when enough prose exists. Sparse prose is never padded. Fenced or indented examples are excluded from summaries. Ellipses indicate excerpt boundaries or clipping. Neither a warning's absence nor an excerpt establishes safety.
2. Select the key in the correct folder. For a targeted read use --section with the exact heading text, without hash signs. Matching folds case and accents. An ATX heading (one to six hash signs followed by whitespace) starts a section ending before the next heading at any depth outside a fence. Duplicate or missing titles require a new selection. The preview lists up to eight heading labels of 80 characters each. Check more_headings for omissions.
3. For cross-section dependencies or an ambiguous excerpt use --detail full with one exact key. With --digest, a changed body triggers note-changed. Fetch a fresh preview and reassess. Check scope, revision and source too. A digest identifies text and cannot authorize an action. Automatic use always adds --auto. Expired and mismatched pinned notes remain excluded. For historical review use explicit history with the key and --detail full only when requested.

```text
python -I -B "<skill_dir>/scripts/memory.py" recall --root "ROOT" --folder "billing" --query "transactional fixtures" --auto
python -I -B "<skill_dir>/scripts/memory.py" recall --root "ROOT" --folder "billing" --key test.engine --section "Constraints" --digest "<returned-digest>" --auto
python -I -B "<skill_dir>/scripts/memory.py" recall --root "ROOT" --folder "billing" --key test.engine --detail full --digest "<returned-digest>" --auto
```

## Control the context cost

Use --complexity simple for a narrow fact, standard for ordinary work and complex for multi-step investigations. For auto, the helper uses request shape as a proxy for task complexity. It cannot see the caller's remaining context window.

| Automatic request | Maximum serialized characters |
| --- | ---: |
| Exact section or full detail | 22,000 |
| History or five or more distinct query words | 9,600 |
| One key or one to two query words | 2,400 |
| Other requests including startup | 4,800 |

Explicit complexity selects 2,400, 4,800 or 9,600 respectively. An explicit --budget overrides these choices. Reserve space for the task, tool results and final answer before requesting more context. Units are characters for the complete JSON response including the newline. Tokens and UTF-8 bytes differ. Track cumulative costs across calls.

When more is true, the result is incomplete. A requested item is never silently cut into partial Markdown. If required_budget is present, retry with that character budget only if space allows. Otherwise ask for a smaller section, a summary or defer the read. For broad queries narrow the folder or topic before increasing the budget.
