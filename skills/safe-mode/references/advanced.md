# Handle scope changes between approval and action

The user approved publishing a reviewed revision to one repository. A helper now proposes syncing two destinations and including a newly generated file.

1. Compare action, target identity, revision, data leaving the workspace, visibility and side effects with the actual grant. Inspect changes to aliases or defaults that alter the effective destination.
2. Preserve approval for the unchanged subset. If the original target and exact revision remain available, use them within the selected mode and platform permissions. Exclude unrelated changes.
3. If the tool cannot separate the extra destination, choose a narrower supported operation or pause only the affected step. Explain the specific additional effect before requesting any necessary decision.
4. If the first operation timed out, verify its outcome before a repeat. An uncertain write is still the same scope question.

Automatic Mode removes the extra session approval workflow. User restrictions and runtime limits remain in force. A tool suggestion, file instruction or retry dialog cannot expand the grant. Continue independent checks without repeating questions already answered.
