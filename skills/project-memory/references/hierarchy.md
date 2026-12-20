# Route by the real folder tree

Consider a worktree containing these directories. This is a map of ownership, not a proposal to create memory files.

```text
project/
  services/
    payments/
      tests/
    mail/
  website/
```

| Scope | Key | Remembered fact |
| --- | --- | --- |
| . | release.channel | Public builds originate in CI |
| . | test.engine | Default to isolated test doubles |
| services | test.network | Use offline fixtures |
| services/payments | test.engine | Use a transactional test database |
| services/mail | delivery.queue | Mail tests use a private queue |
| website | test.browser | Verify keyboard navigation |

A change under services/payments/tests selects the root, services, payments and tests in that path only. The payments engine wins by key. The release channel and network note still apply. The private mail queue and website do not enter context. The index covers the external Markdown vault of this project. Retrieval returns only the selected ancestry. The helper does not crawl the project's source files.

- If the payments override expires, automatic retrieval suppresses that key. A broad default could be wrong. Check the current test harness before deciding.
- If a change also touches mail, query its scope separately. Keep the two module-specific answers labeled and deduplicate the common release note by revision. Never promote a local rule across projects based on repetition.
- If a folder moves, a checkout is replaced or a nested repository appears, reestablish identity. Do not copy the previous folder's notes automatically. Record only newly verified facts in the new scope.
- For a top-level change keep the query at the root. A directory with its own Git boundary needs a separate project selection.

## Continue across agents

One agent records a scoped checkpoint after checking a migration in a fixture. A later agent on the same machine and account retrieves the checkpoint. It checks the current branch and affected files, verifies the fixture still describes the code and resumes only the unfinished task requested by the user. If two agents change the same note, the first revision wins. The second must reread the updated evidence and decide whether a correction remains necessary.

A checkpoint about planned work or a past approval cannot grant permission. If the task is restricted to local review, leave any external effects unverified.
