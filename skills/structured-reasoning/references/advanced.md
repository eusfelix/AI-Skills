# Disprove a plausible plan with a minimal conflict

Three tasks each need a different operator in the same time slot. A and B require a certification held only by Mira. C can use Dan or Ioana. There are three operators for three tasks and each task has an eligible operator.

1. State constraints at the same time and scope. List allowed sets: A = {Mira}, B = {Mira}, C = {Dan, Ioana}.
2. Inspect the tightest subset. A and B together require two distinct operators and have only one. That pair alone proves infeasibility.
3. Identify the smallest change that would matter. Moving C does nothing. Moving B to another slot or providing another qualified operator could work.
4. Verify a concrete arrangement after each proposed change, including the constraints previously left implicit such as duration and availability.

If “same time” was an assumption, present the two branches. Keep required qualifications fixed. Distinguish a proven conflict from failure to find a solution by one greedy ordering.
