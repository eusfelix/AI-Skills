# Check the local runtime

Probe once per client environment and after a runtime failure. Use the actual installed helper. Do not execute a script from the target project. In a shell, resolve a trusted interpreter outside the project. On Windows try an installed Python 3 launcher or python.exe. On Linux and macOS prefer python3. Skip installer aliases and managed launchers that would download a runtime without consent.

```text
python3 -I -B "<skill_dir>/scripts/memory.py" doctor
```

The check needs no project path, touches no notes and runs a SQLite query in memory. Look for ready=true. If the launcher is unavailable, try another already installed interpreter. A missing helper requires repairing the catalog installation. Permission errors, inaccessible storage and damaged notes require separate diagnosis.

## Offer to fix a missing prerequisite

If no compatible interpreter works, explain the missing dependency in the user's language. Offer to install it automatically, stating the proposed package, trusted source, scope and any elevation. Examples:

> Python 3.10+ with SQLite support is missing. I can install a compatible version for your account, then check it and resume your request. Do you want me to continue?

> Lipsește Python 3.10+ cu suport SQLite. Pot instala automat o versiune compatibilă pentru contul tău, apoi verific și reiau cererea. Vrei să continui?

Reuse explicit installation authorization when it covers this action. Otherwise wait for agreement. Respect offline, managed-device and read-only constraints. If declined, stay in the current conversation and skip persistence. Do not repeat the offer each turn.

- **Windows** — check available package IDs and publisher with WinGet. Choose an official supported Python 3 package, prefer a user installation and verify the resulting executable. See [Python on Windows](https://docs.python.org/3/using/windows.html).
- **macOS** — use the existing trusted package manager or a signed [Python installer](https://www.python.org/downloads/). Check privileges first. Leave Apple's runtime untouched. See [Python on macOS](https://docs.python.org/3/using/mac.html).
- **Linux** — identify the distribution and use its supported packages. Check whether it splits the Python SQLite extension into a separate package. Preserve the system interpreter. See [Python on Unix](https://docs.python.org/3/using/unix.html).

A standalone SQLite executable cannot supply the [Python sqlite3 module](https://docs.python.org/3/library/sqlite3.html). Use a distributor build with support for it. No third-party pip dependencies are needed.

After an agreed installation rerun doctor from the agent's environment, then resume the original operation once. If a previous write might have completed, reconcile its revision first. Installing a prerequisite never enables memory for another project.
