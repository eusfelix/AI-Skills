# Load skills by intent

Honor explicit requests. Match intent to the specialist. Prefer OpenCode’s native browser skill when available. Skip extra helpers for routine work.

Call `skill` by exact ID on a match. Load progressively and reuse.

| When this step needs help | Load |
| --- | --- |
| Implement features, refactor module architecture, fix API bugs or add unit tests. Review a diff or pull request when asked and before significant commits. „Bug în codul aplicației”, „teste de regresie”, „code review înainte de commit”. | `software-engineering` |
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

Load `safe-mode` for consequential actions or direct mode requests. Avoid recursive routing. Respect unavailable or denied tools, continue permitted work and disclose material gaps. Recommendations alone never authorize execution.
