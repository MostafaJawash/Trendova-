# Requirement 6 state

## Done

- Step 1 code: compose `obs` profile and all provisioned configuration under `observability/`; no volume was deleted.
- Step 2 code: API/worker/RabbitMQ/inventory metrics and provisioned seven-panel Grafana dashboard.
- Step 3 code: four Prometheus rules and Mailpit Alertmanager receiver.
- Steps 4-5 code: JSON logging/redaction, nginx request ID, Python context, gRPC metadata, outbox column and RabbitMQ headers/payload, worker restoration.
- Step 6 tooling: `scripts/grep_secrets.py`.
- Compose configuration and Python byte-compilation passed. The inventory Go image was built successfully with `go build -mod=vendor` inside Docker.
- Live stack verified on 2026-11-29: 3 app + 3 worker targets UP, RabbitMQ UP, inventory TCP probe UP, and Grafana/Prometheus/Alertmanager/Loki available.
- `load_500.py`: 500/500 HTTP 200, 54.28 req/s, p95 925.37 ms, and app distribution 158/189/153.
- Req 6 collect-only: 10 tests. Latest full Req 6 run: 10 passed in 47.98 s. Legacy non-Req3/4/5/6 run: 20 passed, 1 skipped in 30.78 s.
- Demo rehearsal: quick PASS in 5.969 s; full PASS in 79.532 s (`docs/req6/results/latest.json`).

## Next

1. For the oral demo, open Grafana and run `python scripts/demo_req6.py --quick` or the full script.
2. If alert thresholds are changed, re-run the measured load and fault evidence before presenting a new value.

## Open issues

- Live stack, 500-request load, Req 6 suite, ServiceDown delivery, correlation trace and secret scan are verified. QueueBacklog/HighErrorRate/DeadLetterGrowing fault proofs remain **NOT VERIFIED**.
- Alertmanager real implicit-TLS SMTP is not selected for automated runs; Mailpit is the safe default.

## Exact resume commands

```powershell
docker compose -p trendova-req3 --profile req4 --profile test --profile obs up -d --build --scale app=3 --scale worker=3
python scripts/demo_req6.py --quick
```
