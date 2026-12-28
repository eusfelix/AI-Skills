# Load skills by intent

Honor explicit requests. Prefer OpenCode’s native browser skill. Skip routine helpers.

Call `skill` by exact ID. Reuse loaded skills.

| When this step needs help | Load |
| --- | --- |
| Choose between tools with unclear capabilities, incomplete output or pagination. „Ce instrument aleg? Rezultatul e trunchiat.” | `tool-use-discipline` |
| Interrupted job, partial batch or uncertain write after timeout. Reconcile before retry. „Operațiunea s-a blocat. Pot relua fără să dublez?” | `error-recovery` |
| Implement features, refactor module architecture, fix API bugs or add unit tests. Review a diff or pull request on request and before significant commits. „Bug în codul aplicației”, „teste de regresie”, „code review înainte de commit”. | `software-engineering` |
| Built-in browser fallback for open tabs, forms or screenshots. „Folosește browserul intern.” | `in-app-browser` |
| Review shell commands on request, before consequential execution or for uncertain targets, quoting or flags. „Verifică această comandă înainte să o rulez.” | `command-validation` |
| Conflicting requirements, interacting constraints or a hidden assumption. „Se contrazic cerințele?” | `structured-reasoning` |
| Comparing options by cost, risk and reversibility. „Ce variantă alegem?” | `decision-making` |
| Ordering milestones, dependencies or parallel work. „Fă un plan pe etape.” | `task-planning` |
| Choosing skills for a mixed request. „Ce skill-uri combin?” | `skill-orchestrator` |
| Auditing unsupported claims, invented flags or citations against evidence. „Separă faptele de presupuneri.” | `anti-hallucination` |
| Double-check a critical result, calculations or edge cases independently. „Verifică din nou rezultatul.” | `self-verification` |
| Recurring incident or postmortem after recovery. „Cum prevenim repetarea incidentului?” | `root-cause-analysis` |
| At first project task each session run start. If enabled recall by folder and save verified progress. Enable, disable or forget persistent memory. „Activează memoria”, „dezactivează memoria”, „ține minte”, „uită regula salvată”, „ce am decis?” | `project-memory` |
| Save, import, list or use stored credentials, tokens and passwords from a private vault. „Activează seiful”, „folosește tokenul salvat”, „salvează parola de la server în seif” | `secrets-vault` |
| Handoff or resuming a long conversation. „Rezumă conversația pentru predare, păstrează deciziile și restricțiile.” | `context-management` |

Load `safe-mode` for consequential actions or mode requests. Avoid recursion. Respect denials and disclose missing capabilities. Recommendations never authorize execution.
