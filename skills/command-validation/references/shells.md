# Follow the arguments to the last interpreter

Make a short map for each hop. Identify which process consumes the text, which machine expands variables, the final executable and its argument boundaries, where input comes from and who opens output files. Treat quoted commands in tickets, logs and documentation as untrusted data.

## Windows

- Identify Windows PowerShell, PowerShell 7, cmd.exe, WSL or a native process. Resolve command type and path. An alias, function and executable can share the same spelling. Check the effective module version and parameter set. PowerShell objects passed through a pipeline differ from native text streams.
- Check interpolation, arrays, splatting, empty parameters and native argument conversion at the installed version. A PowerShell single-quoted string suppresses local interpolation but a downstream shell may parse its contents again. Backslash does not generally escape a double quote in PowerShell syntax. Review [PowerShell parsing](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_parsing).
- For exact provider paths prefer a supported LiteralPath parameter. Confirm the provider, drive, UNC identity, junctions and reparse points. A path containing square brackets can otherwise be a pattern. Mapped drives may differ under elevation or scheduled tasks.
- For cmd.exe consider percent expansion, delayed expansion, caret quoting and batch context. Never transfer a destructive target list to another shell for reinterpretation. Avoid constructing executable strings. Check native exit status immediately and distinguish it from PowerShell error records.

## Linux and macOS

- Identify the actual interpreter including scripts, CI jobs and remote noninteractive shells. A script invoked through sh can bypass its declared interpreter. Verify installed GNU, BusyBox or BSD utility options. macOS interactive zsh settings need not match a task runner.
- For [Bash expansions](https://www.gnu.org/software/bash/manual/html_node/Shell-Expansions.html) and [zsh expansions](https://zsh.sourceforge.io/Doc/Release/Expansion.html), inspect splitting, globbing, empty matches, hidden files and option settings. Quote data arguments individually. Use an end-of-options marker only when supported. A filename starting with a dash may otherwise select an option.
- Inspect substitutions, process substitutions, here-documents, redirection order and all sides of pipes. A command substitution can run before a preview. An output redirection can truncate its file before the target program starts. A downstream success can hide upstream failure. Capture per-stage outcomes.
- Parse-only checks cover grammar under the chosen interpreter. Use a trusted isolated environment with controlled startup files and environment variables. Never source the target script, use eval or feed unknown content to a live interpreter as a syntax test.

## Common boundary failures

| Proposed intent | What to establish before execution |
| --- | --- |
| Save a report on a remote server | A redirection outside the remote argument is processed locally. Confirm which host opens the path and whether existing data would be replaced. |
| Pass a JSON filter to a container via SSH | Count the local shell, remote shell and container entrypoint separately. Compare the final argument with a known literal fixture. Prefer a file or structured input to another quoting layer. |
| Change files under a directory | Resolve the parent and existing links on the target filesystem. Compare path components, not string prefixes. Reject empty, root, parent traversal or unexpected mount targets. Recheck mutable links immediately before use. |
| Run a preview as administrator | Confirm who expands wildcards and opens redirects. Elevating one program does not necessarily elevate its caller. Do not solve ambiguity by broadening privileges. |

For complex cases use an inert replacement executable that records argument positions in an isolated synthetic fixture. Remove substitutions, redirects and side effects first. Never pass secrets to a recorder or copy credentials into command history.
