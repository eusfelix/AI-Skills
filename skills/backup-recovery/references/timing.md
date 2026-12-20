# Can we meet the recovery targets?

Use [the recovery fixture](../examples/restore.json) and [offline calculator](../scripts/check_restore.py). Run from the installed skill directory with Python 3.10+, using python3 or py -3 as appropriate.

```text
python -B scripts/check_restore.py examples/restore.json
```

All times are whole minutes. For each required component supply closed intervals [youngest age, oldest age] relative to the same incident cutoff. A snapshot is [age, age]. Use continuous ranges only for verified uninterrupted replay coverage. Split intervals at gaps. Align clocks, round ranges inward and exclude corrupt or unverified copies. If a component has no known coverage, stop and report missing evidence.

The database can recover 2–9 or 18–45 minutes back. Uploads cover 12–30 and the queue 5–40. Their newest common point is 18 minutes back. The target allows 15. The three-minute breach persists even if restore speed doubles.

Model all remaining tasks as positive durations and prerequisite IDs. Include validation, reconnection and handoff. Elapsed time counts once. The sample needs 8 elapsed + 10 provisioning + 35 database + 12 verification = 65 minutes against 60 allowed. Uploads can run alongside database restore under ideal conditions. Fully serial execution takes 88 minutes at the stated durations. Serialize contended stages explicitly or remeasure with shared bandwidth.

Report both margins, critical path and missing evidence. A common time still requires application consistency checks. Verify key availability and actual elapsed time with an isolated drill. Exit 0 means no modeled breach, 1 a blocker and 2 invalid input.
