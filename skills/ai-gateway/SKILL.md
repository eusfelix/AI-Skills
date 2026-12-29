---
name: ai-gateway
description: "Use when an LLM works in one app but the IDE reports model not found, quota errors, slow streaming or missing tool calls. Trace LiteLLM and OpenAI-compatible gateway routes, model aliases and client permissions. „Modelul nu apare în client după ce am adăugat un alias.” For a bug inside the calling app use software-engineering."
---

# LLM gateways and model routing

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Use the client’s actual OS, network and trust store. On Windows call `curl.exe` explicitly, on Linux or macOS use `curl`, or use the installed SDK. Keep request JSON in a private UTF-8 file and credentials in the client’s secret store.

For a matching case, see [Diagnose missing or duplicated tool calls](references/advanced.md).

**An alias works in one client only.** Compare one synthetic exchange at the same alias, route and tenancy. Record the endpoint family, streaming mode, first structured tool event and final completion marker at each hop. A successful plain reply does not exercise streaming. If a completed non-streaming response survives but a fragmented call fails, compare the reconstructed arguments by call ID before changing model parameters. Keep credentials and real prompts out of traces.

Use an existing client or a sanitized captured exchange first. A missing SDK and a gateway refusing access require different remedies. If a program is missing, follow the missing dependency rule in `safe-mode`.

Trace client → configured API base → gateway → public alias → deployment → provider. Record exact versions, model identifiers, request type, caller scope, a sanitized request ID and time. Avoid dumping configurations, keys or prompts. Check current provider and gateway documentation for the installed version.

## Localize before changing settings

| Observation | Discriminating check |
| --- | --- |
| UI lists alias, client cannot | Compare effective endpoint, API prefix, same caller's model list, team/key scope and client filters |
| 401 or 403 | Identify which hop rejected the call from response and correlated logs. Check identity and grants with values redacted |
| 404 | Compare method and route, duplicated /v1 prefix, proxy rewrite and exact model name |
| 400 or 422 | Start with the minimum supported request. Add one option at a time, checking context size, tools and response format |
| 429 or timeout | Separate gateway quota, provider rate, queue delay and transport deadline. Honor retry hints and bound total attempts |
| First tokens arrive, stream stalls | Compare streaming and non-streaming for the same model. Check proxy buffering, termination event, idle timeout and client parsing |

## Prove an alias

1. Compare a working control and candidate using the same authorized client identity. Start with a synthetic short input under the approved usage budget. A model listing alone does not establish inference access. Verify the routed deployment if logs allow.
2. Test required capabilities independently. Validate returned JSON with the actual schema. Use a harmless mock tool and check arguments, call ID and the follow-up tool result. Simulate an interrupted stream before enabling retries that might duplicate effects.
3. Keep alias changes scoped and reversible. Check fallbacks for privacy, residency, feature and cost compatibility. Never widen a shared key's access to make a smoke test pass. Verify the intended client after any authorized change.
4. For weaker models compare identical fixtures with one variable changed. Score exact task outcomes, invalid tool calls, unsupported claims, time to first token, total latency and usage. Include failure cases and repeated trials before claiming improvement.

Report which hop failed, tested caller scope, evidence, change, limitations and the previous routing target. [LiteLLM health checks](https://docs.litellm.ai/docs/proxy/health)

Use the selected `safe-mode` session preference for consequential actions. Follow the [expert-team contract](references/expert-team.md) with a model gateway engineer and an independent client compatibility reviewer.
