# Accounts, quotas, APIs and server-wide incidents

## Reconcile identity before acting

1. Locate the exact server and account using [List Accounts](https://docs.cpanel.net/whm/account-information/list-accounts/). Compare account username, owner, primary domain, additional domain mappings, assigned IP, package and status. A reseller's limited view cannot establish global absence. Never dump a server's customer list into chat.
2. Distinguish account suspension, billing suspension, domain expiry, resource limits and a failed service. Check the recorded reason and who owns reinstatement. A paid invoice does not clear an administrative hold.
3. For quota complaints compare filesystem free blocks, inode exhaustion, per-user quota, mailbox usage, database usage, backup staging and applicable hosting limits. Check provider-specific CPU, memory, process and I/O controls only if installed. Increasing disk quota cannot repair an exhausted filesystem.
4. For feature changes compare effective account settings with package defaults, feature lists and reseller privileges. Determine affected subscriptions before editing shared packages. Preview a representative account first. Preserve outliers and existing overrides.

## Supported automation

Use [WHM API 1](https://api.docs.cpanel.net/whm/introduction/) for supported WHM operations and the relevant cPanel UAPI for account operations. Verify the exact method, release, feature availability, parameters and identity. Prefer a scoped token and trusted TLS. Keep tokens out of URLs, logs, examples and command history. Do not obtain broader rights simply because the current role cannot see an account.

For each request record the tenant, current owner, approved change, operation result and postcondition. Distinguish HTTP transport success from the API's status and warnings. For asynchronous work check the session or task log. If a call times out, reconcile actual resources and audit records before retrying. Do not attempt a second creation on another server to bypass ambiguity.

## Shared failures

Use [Service Status](https://docs.cpanel.net/whm/server-status/service-status/) and the [product log map](https://docs.cpanel.net/knowledge-base/cpanel-product/the-cpanel-log-files/) to locate the relevant interval. Compare panel availability, website and mail paths, resource pressure, recent updates and dependencies. A working WHM login cannot establish that customer sites are healthy. A single customer's PHP error rarely justifies a global restart. Bound log reads and redact names, message bodies, authentication material and customer data.

For version or package changes inspect OS support, release tier, vendor plugins, EasyApache profile, installed services and backup recoverability. Estimate rebuild time and disruption. Validate panel, TLS, PHP, scheduled tasks, database connectivity and mail on representative accounts after each wave.
