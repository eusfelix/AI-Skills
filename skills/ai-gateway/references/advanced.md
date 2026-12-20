# Diagnose missing or duplicated tool calls

Pin one synthetic turn to an alias, model revision and caller. Choose an inert lookup with a required numeric argument and a known return value. Compare each boundary using redacted call IDs.

- No schema in the outbound request: inspect client discovery, permissions and serialization. A model change cannot restore a tool the client never advertised.
- Schema present, no structured call: compare provider capability, tool choice, prompt and actual fallback deployment. A JSON-looking paragraph is text.
- A call appears twice: distinguish streamed argument fragments from two complete calls. Reconstruct by request and call identity. Check reconnects and who executed the action before allowing another attempt.
- Result delivered but ignored: inspect call ID correlation, follow-up message order and truncation.

Replay one harmless request with streaming off and on under identical conditions. Report the first changed boundary and whether the client, gateway or provider actually observed the result. Never use a real write as a capability probe.
