# Scheduled jobs

Create the job for the user, within the authorization they gave. Use absolute paths for Python, the script and the working directory. Use the stable helper path returned by start, because a client's skill cache can move. Keep the job's script in the project or another lasting folder.

An entry tied to a project needs `--project` with the project folder right after `run`, as in `run --project "C:\Projects\shop" --output "C:\Jobs\shop.log" database -- ...`. Global entries need nothing extra. No case asks a question or waits.

First run the exact command manually. Then trigger the scheduled job once and check its exit code and result. A successful manual run does not prove that the scheduler uses the same account.

## Windows Task Scheduler

| Setting | Result |
| --- | --- |
| Run only when user is logged on | Default choice. No password needed. Skipped while signed out |
| Run whether user is logged on or not, password stored | For jobs that must run while signed out. Windows asks for the account password once |
| Do not store password (S4U) | Avoid. Microsoft documents [no access to network or encrypted files](https://learn.microsoft.com/windows/win32/api/taskschd/ne-taskschd-task_logon_type) and decryption may fail |
| SYSTEM or a different account | Cannot use this user's vault |

Use `scheduler_python` from start as the program. It is `pythonw.exe`, which opens no console window, not even for the job's own program. It has no output streams, so write the masked output and any vault error to a file with `--output`. Arguments, on one line:

```text
-I -B "C:\Users\Name\.ai-skills-secrets\vault.py" run --output "C:\Jobs\ha.log" homeassistant -- "C:\Path\python.exe" "C:\Jobs\ha_state.py" sensor.example
```

## Linux and macOS

Add the job to the crontab of the user who saved the secret. Cron has a short PATH.

```text
*/15 * * * * /usr/bin/python3 -I -B /home/USER/.ai-skills-secrets/vault.py run --output /home/USER/jobs/ha.log homeassistant -- /usr/bin/python3 /home/USER/jobs/ha_state.py sensor.example
```

The file given to `--output` grows. Rotate or trim it. For a systemd service set `User=` to the same account. On macOS prefer a LaunchAgent for that user. The system can block cron and launchd from Desktop, Documents and Downloads, so keep the job's script elsewhere.

## Failures

| Exit or message | Check |
| --- | --- |
| 125 `not-found` | The secret was never added, or the job runs under another account |
| 125 `belongs-to-another-project` | Add `--project`, or the entry was moved after the job was created |
| 125 `cannot-decrypt-for-this-account` | Windows account, logon type or a password reset |
| 125 `program-not-found` | Use the full path to the program |
| Warning `expires-soon` or `expired` | The job still runs. Ask the user for a new token |
| Any other code | The program itself. For Home Assistant 401 replace the token |
