# Orders, service lifecycle and the module queue

1. Reconstruct the expected trigger. Check product type, module assignment, setup policy, payment allocation, order acceptance, fraud review, manual holds, cancellation requests and service status. A paid invoice may represent renewal or credit rather than a new account.
2. Identify the service's actual server ID, group selection, provider account, username, package, reseller privilege, capacity and module version. Check whether a previous move left a stale association. Check TLS identity and necessary token permissions through the existing connection. A successful connection test does not prove a specific action is permitted.
3. Match timestamps across activity log, module queue, restricted module diagnostics, gateway record and provider state. Enable extra logging only within scope for a bounded interval, redact secrets and restore the previous logging state. A timeout does not establish that the remote action failed.
4. Consult [Module Queue](https://docs.whmcs.com/9-2/troubleshooting/module-queue/) for retry and resolution behavior. Confirm the installed version and any custom retry workers. A resolved queue item is not proof of a working service. Avoid bulk retry where some operations may already have succeeded.

| Remote evidence | Next action |
| --- | --- |
| No matching resource, authorized view complete, failure cause understood | Correct the prerequisite, confirm no concurrent worker and consider one authorized retry for that service. |
| Exactly one matching resource | Compare owner, account, server, domain, package, creation time and service association. Reconcile through the supported workflow before clearing the queue. Do not create again. |
| Multiple matches, partial access or conflicting ownership | Stop dependent actions. Obtain the missing mapping and protect other tenants. Do not change credentials or transfer ownership to make a match. |
| Provisioning succeeded but login fails | Test the correct endpoint, access status and SSO path separately from order state. Do not re-provision to repair login. |

For a [cPanel module](https://docs.whmcs.com/9-2/servers/server-modules/cpanel/) compare the package identifier WHM actually exposes to that principal, reseller ownership, IP assignment, hostname and existing username. Verify the destination after a transfer. For suspension check the business reason and unrelated administrative holds. For termination verify exact provider object, data retention, recoverability and explicit authorization. A refund or cancellation request is not automatic authority to delete data.

Validate the provider account, one correct service association, expected status, next billing event, queue resolution and message history. Record whether each side effect occurred exactly once. Never send a welcome message merely as a test.
