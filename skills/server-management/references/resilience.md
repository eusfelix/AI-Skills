# Test the maintenance wave against another failure

Run [the calculator](../scripts/check_maintenance.py) on [synthetic data](../examples/maintenance.json) from this skill directory. Use Python 3.10+ with python3 or py -3 as appropriate.

```text
python -B scripts/check_maintenance.py examples/maintenance.json
```

Use one interchangeable service pool with measured sustainable capacity after reserves, peak demand in the same units, known zone membership, integer voting weights and a fixed majority or stricter quorum. Keep offline and planned nodes disjoint. Include all existing outages. The thresholds apply to maintenance alone, then separately to loss of each remaining node and each remaining zone. The calculator treats all listed scenarios as required. Report scenarios individually when the actual service objective is narrower.

Five nodes provide 25 units each. One planned outage leaves 100 for demand of 85. Losing another leaves 75 with three votes. Quorum survives but demand exceeds capacity by ten. Losing the east zone instead leaves two votes and only 50 units. No smaller nonempty wave can meet the single-node contingency with this uniform fleet and demand.

Report the first failing scenario and both margins. Test the smallest alternative against the same demand. Verify traffic redistribution, shared dependencies, control-plane reachability, dynamic quorum and replication separately. Reject this model for noninterchangeable shards or partition-dependent votes. Exit 0 means the supplied arithmetic holds, 1 a failed scenario and 2 invalid input.
