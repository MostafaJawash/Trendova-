# Requirement 3 targets. On Windows without make use the python commands shown (same thing).
PY ?= python

phase1:        ## py scripts/run_phase1.py
	$(PY) scripts/run_phase1.py
phase2:        ## py scripts/run_phase2.py
	$(PY) scripts/run_phase2.py
bench-final:   ## full interleaved V0..V4 profile + report
	$(PY) scripts/bench_final.py
demo:          ## full before/after demo (about 8 min)
	$(PY) scripts/demo_req3.py
demo-quick:    ## short demo (about 3 min)
	$(PY) scripts/demo_req3.py --quick
demo-saved:    ## print the saved results without running anything live
	$(PY) scripts/demo_req3.py --from-results

req4-test:     ## Requirement 4 integration tests (stack must be running)
	docker compose --profile test --profile req4 run --rm --no-deps tester tests -m "req4 or req4_latency" -v -s
req4-demo:     ## Requirement 4 evidence/preflight demo
	$(PY) scripts/demo_req4.py
req4-demo-quick:
	$(PY) scripts/demo_req4.py --quick

req5-up:
	docker compose --profile test up -d --build --scale app=3 --scale worker=3
req5-test:
	docker compose --profile test run --rm --no-deps tester tests/req5 -m req5 -v -s
req5-demo:
	$(PY) scripts/demo_req5.py
req5-demo-quick:
	$(PY) scripts/demo_req5.py --quick
req5-down:
	docker compose down

obs-up:
	docker compose -p trendova-req3 --profile req4 --profile test --profile obs up -d --build --scale app=3 --scale worker=3
obs-test:
	docker compose -p trendova-req3 --profile req4 --profile test --profile obs run --rm --no-deps tester tests/req6 -m req6 -v -s
req6-demo:
	$(PY) scripts/demo_req6.py
req6-demo-quick:
	$(PY) scripts/demo_req6.py --quick
obs-down:
	docker compose -p trendova-req3 --profile req4 --profile test --profile obs stop

.PHONY: phase1 phase2 bench-final demo demo-quick demo-saved req4-test req4-demo req4-demo-quick req5-up req5-test req5-demo req5-demo-quick req5-down obs-up obs-test req6-demo req6-demo-quick obs-down

.PHONY: zabbix-up zabbix-setup zabbix-status zabbix-verify-scope zabbix-down

zabbix-up:
	docker compose -p trendova-req3 -f docker-compose.zabbix.yml up -d

zabbix-setup:
	python scripts/zabbix_setup.py

zabbix-status:
	python scripts/zabbix_setup.py --status

zabbix-verify-scope:
	python scripts/zabbix_setup.py --verify-scope

zabbix-down:
	docker compose -p trendova-req3 -f docker-compose.zabbix.yml stop
