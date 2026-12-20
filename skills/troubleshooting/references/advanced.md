# Separate two faults hidden behind one symptom

A report fails after an application change and an input export change. Reproduce in a safe fixture with the old and new combinations. Keep the environment and success criterion fixed.

| | Old input | New input |
| --- | --- | --- |
| Old app | Pass | Invalid date |
| New app | Missing field | Missing field |

The new application's early failure hides the date problem. Rolling it back restores old inputs only. Capture the earliest failing stage and a stable signature for each cell.

- If each change passes alone and the combination fails, test the interface assumption between them.
- If each change fails alone, track both defects. After resolving the first, rerun the entire matrix to expose masked failures.
- If identical inputs alternate between outcomes, record state, timing and ordering before bisecting revisions. A single pass cannot classify an intermittent case.

Use the smallest representative failing input and one known-good control. Close only after verifying the original user path and adjacent working cases.
