# Classify an interrupted push when the remote has moved

Record the intended commit C, previously observed tip B, repository and exact destination ref. Preserve local work. A lost connection leaves the server outcome unknown.

When authorized, inspect the exact remote ref afresh and obtain enough history to compare ancestry. A cached tracking branch can be stale. In shallow clones a missing parent can make history inconclusive.

| Observed remote tip R | Interpretation |
| --- | --- |
| R equals C | Intended tip is present. Verify any required downstream check separately |
| C is an ancestor of R | Work is included in current history. Inspect later reversions before claiming the behavior is live |
| R equals B | No visible advance. Check rejection, branch policy and pending work before retrying |
| R and C diverge | Preserve both histories. Integrate under repository policy and retest |
| Ref absent or inaccessible | Confirm identity, permissions and intended creation or deletion before acting |

A squash or cherry-pick can preserve changes under another ID. Compare the actual patch and behavior before duplicating it. Never force a branch backward to make verification easier.
