# Prove the row grain before recommending a join

Two catalog assets both contain order_id. One has a row per order and the other a row per shipment event. A matching name does not establish a safe reporting join.

- Read ownership, business definition, key namespace, update lag, deletion policy and lineage for the exact versions. Identify which time column governs the requested period.
- Use approved metadata or aggregate checks to establish uniqueness, missing keys and multiplicity. Distinguish declared constraints from observed behavior. Keep row-level data private.
- Test a synthetic case. Orders A and B total 70 and 30. A has three events, B has none. An inner join summed by order value gives 210. A left join gives 240. The order total is 100.
- For order-level reporting reduce events to the required grain before joining. Decide what missing events mean. Reconcile counts and totals against the independent order source.

If the question concerns historical state, demand an as-of rule. Today's latest event can leak future information into yesterday's report.
