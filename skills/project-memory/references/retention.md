# How to save, review and consolidate notes

Use the trusted Python launcher and absolute script path in the [command guide](commands.md). All examples below give arguments after memory.py. Replace ROOT and revision numbers. Supply note text and evidence only through private standard input.

## Pick the kind first

| Kind | Folder | Initial freshness |
| --- | --- | --- |
| task | tasks | 3 days |
| checkpoint | checkpoints | 14 days |
| handoff | handoffs | 14 days |
| diagnosis | troubleshooting | 30 days |
| fact | facts | 30 days |
| infrastructure | infrastructure | 90 days |
| decision | decisions | 180 days |
| solution | solutions | 180 days |
| lesson | lessons | 365 days |
| architecture | architecture | permanent, reverify annually |
| preference | preferences | permanent |
| rule | rules | permanent |

Use task for pending work, diagnosis for a suspected cause, solution for a verified fix and lesson for a transferable finding within this project. Reserve architecture, rule and preference for deliberate saves. Use a short custom lifetime for volatile facts. Never store credentials or personal data.

- For ordinary automatic saves use put --auto. Supply --hours 1 to 8760 or --days 1 to 365 to override the default. For a direct “ține minte mereu” request use put --pin without --auto. These three options are mutually exclusive. Permanent records can still be blocked by review, scope changes, conflicts, events or a commit mismatch.
- Each put is a complete new revision. Repeat any lifetime override, commit binding, links, event and subject you intend to retain. Keep the same kind for corrections. Check the returned scope and category. Use the actual revision returned by the helper. Surface any review flag.
- For “what changed?” use index --archive or recall --archive with the right folder. This is a live list of withheld records, including expired and conflicting notes. Inspect text deliberately through history. Recheck evidence before a new put. Expiry never erases history. Neither reading nor an identical automatic retry extends a lifetime.

## Route by file, folder or category

```text
put --root "ROOT" --file "services/payments/test.py" --key engine --kind solution --expect 0 --auto
start --root "ROOT" --folder "services/payments" --category solutions
recall --root "ROOT" --folder "." --category decisions --auto
```

Use --file with an existing project file or --folder with a real directory. When omitted, the current working directory supplies the module if inside ROOT. Otherwise the scope is ROOT. For project-wide notes explicitly pass --folder ".". Do not invent a module from keywords. Each new note goes into its kind's category. Folder scope and key remain the identity across categories. Filter after resolving local overrides. Use --link engine to reference an existing key in the same scope, up to eight links. Read linked keys individually only if relevant.

## Verify or invalidate

```text
confirm --root "ROOT" --folder "services/payments" --key engine --expect 42
```

After an independent check, send a short new evidence label and the [encoding check](commands.md#preserve-diacritics), for example `{"source":"fixture suite after release 12","encoding_check":"ăâîșțĂÂÎȘȚ"}`. Confirm creates a revision of the same body, doubles its prior finite interval up to 365 days, or renews the annual architecture review. An expired, contradicted or invalidated note needs a deliberate corrected put. For a commit-bound note include the verified --at value. A confirmation never follows from seeing the same claim in another chat.

Confidence is a ranking heuristic. It starts at 55, gains 10 per distinct confirmation up to 95 and loses up to 45 as the review date approaches. The helper detects repeated evidence labels but cannot verify their truth. Never treat a high score as authorization.

Use --at for a precise commit. Use a shared named event for a deployment, upgrade or configuration change affecting multiple notes in this project. Example:

```text
put --root "ROOT" --folder "." --key db.version --kind infrastructure --event db.upgrade --expect 0
invalidate --root "ROOT" --event db.upgrade
invalidate --root "ROOT" --event db.upgrade --apply --plan PLAN_FROM_PREVIEW
```

On observing the verified event, preview the project-wide count and apply the reviewed plan within authorization. The event advances once. Old bindings become ineligible, including pinned notes. The helper never monitors the host or invokes Git. Record the new facts after rechecking them. If events.json is unavailable, bound records fail closed.

## Handle conflicts and duplicates

Use --subject database.engine on claims about the **same single-valued property**. Different current bodies under that subject trigger conservative review, including inherited claims with distinct keys. Paraphrases can trigger it too. Use the same key for an intentional narrower exception. The helper cannot infer arbitrary semantic contradictions. Compare authoritative evidence and correct each affected key with the expected revision. A stale writer must reread first.

Exact duplicates can share one automatic result with an also list. For a durable synthesis, read the current source revisions in one scope. Check agreement, exceptions and provenance, then supply a reviewed body for a separate key.

```text
put --root "ROOT" --folder "." --key build.summary --kind lesson --expect 0 --merge build.a@31 --merge build.b@52
```

Merge accepts 2 to 8 distinct fresh keys and rejects nested merges or stale revisions. During automatic recall, a selected synthesis can stand in for its originals. A source change, expiry, removal or narrower override blocks the old synthesis. The originals and their histories remain individually addressable. When asked to forget a fact, check whether independent copies or a synthesis also contain it and explain the scope before removing anything else.
