# Check finalized movements offline

For an invoice with repeated callbacks, compare finalized captures less finalized refunds with a ledger on the same gross basis. Use a single environment, provider, account, invoice, currency and cutoff. Use synthetic identifiers. Never feed raw webhook payloads to the [local checker](../scripts/reconcile.py).

Prepare a UTF-8 file like this example. Use the provider's integer minor units. A refund needs its own operation ID and a parent capture ID. Map operation IDs into distinct namespaces if the provider reuses IDs across types.

```json
{
  "account":"a", "currency":"RON", "invoice":"i", "ledger_net":8500,
  "events":[
    {"account":"a","currency":"RON","invoice":"i","event":"e1","operation":"r","kind":"refund","amount":1500,"capture":"c"},
    {"account":"a","currency":"RON","invoice":"i","event":"e2","operation":"c","kind":"capture","amount":10000,"capture":null},
    {"account":"a","currency":"RON","invoice":"i","event":"e3","operation":"r","kind":"refund","amount":1500,"capture":"c"}
  ]
}
```

Run with Python 3.10+ using the local launcher, for example python3 on macOS and Linux or py -3 on Windows.

```text
python -I -B "<skill_dir>/scripts/reconcile.py" "fixture.json"
```

The example yields 10000 captured, 1500 refunded, 8500 net, zero difference and one additional event for the same operation. The result excludes fees, disputes, currency conversion and cross-invoice allocations.

- Exit 0 means these amounts match. Separately verify completeness, authenticity, cutoff and the number of delivered services.
- Exit 1 means a discrepancy. Positive net_minus_ledger means this provider sample exceeds the ledger. Trace the missing allocation before considering corrections.
- Exit 2 means the input cannot support a comparison. Resolve missing parent captures, reused IDs with conflicting details, mixed scope or excess refunds. Do not silently drop disputed or pending movements. Report them separately and withhold a final verdict.

Limits are 4 MiB, 10,000 rows, 1–80 ASCII letters, digits, dot, underscore or dash per ID and 10^15 minor units per amount. The checker performs no service calls or accounting changes.
