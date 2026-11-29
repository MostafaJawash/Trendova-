# Zabbix state

## Done

- Created an isolated Zabbix compose file with its own PostgreSQL volume.
- Added an idempotent, stdlib-only provisioning script and written-only test/demo plan.
- Kept the official Prometheus, Alertmanager, Grafana and Loki stack unchanged.
- Live setup was run against http://localhost:8080. The Admin password-change path now supplies current_passwd only when falling back to the initial Admin/zabbix login; it then logs in again using the configured password without printing it.
- The script disabled Guest through the built-in Disabled group and disabled the default Zabbix server host.
- Zabbix API compatibility fixes made during the live run: login is token-free, item updates omit hostid, action creation omits unsupported tags, and status uses a Boolean recent value.

## Next

1. Scope verification is currently FAILED: the disabled default Zabbix server has no linked templates according to the API, but it retains pre-existing local OS items (for example system.*, vfs.*, vm.memory.*, proc.*). Removing them would delete objects not created by this script and conflicts with the safety rule; do not claim the scope is clean.
2. All Trendova hosts currently report unknown in --status. The current custom simple-check item keys do not produce Zabbix host availability; real HTTP-agent/RabbitMQ API item definitions and value-based status reporting still need implementation and verification.
3. Notifications, dashboard widgets, Docker plugin values, RabbitMQ checks, recovery alerts, and resource cost are NOT VERIFIED.

## How to resume

Use the commands in docs/req6/ZABBIX_AR.md. Preserve the disabled default host and do not delete its pre-existing items without explicit approval. Replace the placeholder availability checks with verified HTTP-agent/TCP/RabbitMQ API items, then rerun python scripts/zabbix_setup.py --verify-scope and --status.
