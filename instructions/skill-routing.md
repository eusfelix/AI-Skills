# Load skills by intent

Match the requested outcome to available skill descriptions. Honor explicit requests. For in-app browsing prefer OpenCode’s native browser skill when available. Load the domain specialist when applicable. Skip extra helpers for routine work.

For matching tasks call the `skill` tool by exact ID without waiting for explicit requests. Load one helper at a time and reuse it.

| When this step needs help | Load |
| --- | --- |
| Built-in browser interaction, open tab, forms or screenshots when the native browser skill is absent. „Folosește browserul intern.” | `in-app-browser` |
| Review a shell command on request, before consequential execution or when remote target, privileges, quoting or flags are uncertain. „Verifică această comandă înainte să o rulez.” | `command-validation` |
| Conflicting requirements, interacting constraints or a hidden assumption. „Se contrazic cerințele?” | `structured-reasoning` |
| Comparing options by cost, risk and reversibility. „Ce variantă alegem?” | `decision-making` |
| Ordering milestones, dependencies or parallel work. „Fă un plan pe etape.” | `task-planning` |
| Choosing skills for a mixed request with unclear ownership. „Ce skill-uri combin?” | `skill-orchestrator` |
| Auditing unsupported claims, invented flags or citations against evidence. „Separă faptele de presupuneri.” | `anti-hallucination` |
| Double-check a critical result, calculations or edge cases independently. „Verifică din nou rezultatul.” | `self-verification` |
| Explaining a recurring incident or writing a postmortem after recovery. „Cum prevenim repetarea incidentului?” | `root-cause-analysis` |
| Preparing a handoff or resuming a long conversation. „Rezumă conversația pentru predare, păstrează deciziile și restricțiile.” | `context-management` |

Load `safe-mode` for consequential actions or direct mode requests. Do not recurse into routing. If a skill is unavailable or denied, respect that limit, continue permitted work and disclose any material gap. If asked only which skills to use, recommend them without executing the underlying task.
