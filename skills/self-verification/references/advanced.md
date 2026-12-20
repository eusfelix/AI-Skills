# Check whether the test can actually catch a wrong result

A report claims every invoice appears exactly once. Its row count equals the source count and its total matches. Substituting one invoice for another of equal value defeats both checks.

- Derive the expected identity and population from the original requirement. For recurring invoices a customer ID alone is insufficient. Use the approved business key and period.
- Compare key multiplicities in both directions. Check field values for matched keys, including currency, sign and rounding. Report missing, unexpected, duplicate and changed rows separately.
- Challenge the verifier on a disposable fixture. Replace one key with another of equal value. Change a field while preserving the total. Shuffle valid rows. Each invalid case should fail for the intended reason and valid reordering should pass unless order matters.
- If the verifier reuses the same filtering function as the producer, independently sample excluded boundary records or use a separate reference source.

Report the exact revision and coverage. State what remains unverified if the underlying population was inaccessible.
