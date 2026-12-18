# Lab and operational checks

## Local lab

Copy only the two example YAML files into a fresh empty scratch directory. Use a trusted controller with ansible-core and run from that copy. The example creates lab01.conf, lab02.conf and lab03.conf beside the playbook. It needs no production inventory, SSH or sudo.

```sh
ansible-inventory -i inventory.yml --graph
ansible-playbook -i inventory.yml site.yml --syntax-check
ansible-playbook -i inventory.yml site.yml --list-hosts --limit lab01
ansible-playbook -i inventory.yml site.yml --check --diff --limit lab01
ansible-playbook -i inventory.yml site.yml --limit lab01
ansible-playbook -i inventory.yml site.yml
ansible-playbook -i inventory.yml site.yml
```

Preview should predict a change without creating the file. The canary changes only lab01. The first fleet pass creates the other two files. The last pass should have changed=0, failed=0 and unreachable=0 on all three. Edit one scratch file and repeat. Only that alias should converge again. Inspect actual files, output and handler notifications.

## From a local lab to a Linux fleet

Use a separate inventory for real machines. Keep the local connection and lab playbook out of it. This example uses reserved documentation addresses. Replace them only in the operator's private inventory.

```yaml
all:
  children:
    web:
      hosts:
        web01:
          ansible_host: 192.0.2.11
        web02:
          ansible_host: 192.0.2.12
        web03:
          ansible_host: 192.0.2.13
    maintenance:
      hosts:
        web03:
```

With a reviewed service play targeting `hosts: web`, inspect the rollout without connecting. The commands below assume the example is saved as `staging.yml` and the project's playbook is `service.yml`.

```sh
ansible-inventory -i staging.yml --graph
ansible-playbook -i staging.yml service.yml --list-hosts --limit 'web:!maintenance'
ansible-playbook -i staging.yml service.yml --list-hosts --limit 'web01:!maintenance'
```

Expected sets are {web01, web02} and {web01}. Preserve the exclusion on preview, application and retry. A third host in maintenance leaves only two available. If both are needed for current traffic, defer the rollout even with `serial: 1`. Recheck capacity and membership before each batch.

## Production sequence

1. Resolve the inventory with ansible-inventory --graph and the final play with --list-hosts, including the same inventory, limit, extra variables and playbook path intended for execution. Compare exact identities against the approved list. Check group intersections and exclusions. A successful command can still select zero hosts. Avoid printing full inventories with secrets.
2. Check the first selected host's connection, Python and permissions. The ping module checks Ansible module execution. ICMP, privilege escalation and application health are separate checks. For an unreachable host examine inventory aliases, DNS, jump host, port, known host keys, user, interpreter and become separately.
3. Preview using --syntax-check, --list-tasks and --check where modules support it. Dynamic includes may require runtime inspection. Audit check_mode overrides and delegated calls first. Disable sensitive diff output and use no_log for tasks handling secrets.
4. Save the prior configuration and independent access route. For service updates drain a named canary, deploy a validated candidate, flush relevant handlers, check listener and a real request, then put the node back. Use an explicit limit for the canary. An inventory's first host may vary.
5. For rolling changes use linear strategy and serial. Forks limit simultaneous workers. Choose batch sizes from live redundancy and separate failure domains. A run_once task can run once per serial batch. Put a truly global migration in a separate, controlled, idempotent play with a single owner.
6. Treat any_errors_fatal as a stop mechanism, not rollback. Reconcile already changed nodes and pending handlers. A rescued failure may allow continuation, so explicitly fail after an unsafe or incomplete recovery. Preserve evidence and validate rollback. Never hide failed deployment with ignore_errors or changed_when: false.
7. Refresh inventory and inspect effective state before retrying only the unresolved scope. Confirm that shared prerequisites and handlers still run with any tag or limit filter. Repeat the full intended state check after recovery.

[Target patterns](https://docs.ansible.com/projects/ansible/latest/inventory_guide/intro_patterns.html) · [Handlers](https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_handlers.html) · [Failure handling](https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_error_handling.html)
