# Stop an older run from publishing over a newer release

Run A builds slowly. Run B finishes first and publishes. A then retries its publish step. Both builds passed.

1. Bind each artifact to repository, event, source commit, run attempt and digest. Verify provenance before a privileged job consumes it. Keep untrusted change builds separate from credentials and writable release caches.
2. Define what is movable. A branch preview may track the current head. A pinned release follows its approved tag and exact artifact. Compare the intended revision under that policy.
3. Serialize writers per destination where supported. Recheck the source and destination inside the publishing window. Prefer a conditional update against the observed destination version. A separate earlier check leaves a race.
4. If B supersedes A, mark A superseded. If the destination already contains the intended digest, verify and finish. If it changed unexpectedly, reconcile before another write.

Test the policy offline with reversed completion order, a duplicate delivery and a timeout immediately after publication. Only the intended artifact should remain current.
