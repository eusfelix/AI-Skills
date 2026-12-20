# Review exercise: stock reservations

Review [the proposed change](candidate.py) against [the previous release](baseline.py). Do not edit either file. Give findings with severity, code location, minimal input or ordering, consequence and regression test. Identify what the simulation cannot prove. Try the review before opening the walkthrough.

The caller supplies one validated nonempty request key and a JSON object. There is one product, one tenant and an initial stock of one unit. The old release accepted independent submissions. This change adds retry support and separates preparation from finalization.

- Omitted quantity means one. An explicit quantity must be a positive JSON integer. Reject invalid quantities with 400 before looking up a receipt.
- A successful new reservation returns 201 and a receipt number. Only successful reservations consume stock. Never allocate more units than available.
- Retry of a successful key with the same normalized quantity returns 200 with the original receipt even after stock is exhausted. A different valid quantity under that key returns 409. An unsuccessful request does not reserve the key.
- A new request with insufficient stock returns 409 without a receipt. Every rejected call leaves stock and receipts unchanged.
- The scheduler may prepare two requests before finishing either. Each finish runs uninterrupted in this simulation. It may lose the response and repeat the request. Preparation alone has no effect.

The files are intentionally small teaching fixtures. Do not use them as a production inventory system.
