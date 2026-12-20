# Size a maintenance wave against simultaneous failures

Five equal voting members span three zones, distributed 2/2/1. This example needs three votes and each member also serves 25 units of traffic. Demand is 85 units.

- Removing two members preserves three votes but leaves capacity of 75. Availability already fails the traffic requirement.
- Removing one leaves capacity of 100. One additional failure drops it to 75. If that failure must be tolerated throughout maintenance, no wave is feasible as designed.
- Losing a two-member zone during maintenance elsewhere leaves only two votes. Check correlated failures separately from individual node loss.

Use the actual voting rules, witness behavior, leader placement, reserved capacity, load distribution and dependency health. Rehearse on a representative canary after prerequisites are met. Define abort criteria using error budget, replication lag, capacity and recovery time. Gate each next wave on restored redundancy and a full observation window. A process reporting ready may still be catching up.
