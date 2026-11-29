#!/usr/bin/env python3
"""Requirement 6 evidence demo; Python 3.13 stdlib only, ASCII output."""
import argparse,json,subprocess,sys,time,urllib.parse,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];RESULT=ROOT/"docs/req6/results/latest.json"
def get(url):
 try:
  with urllib.request.urlopen(url,timeout=10) as r:return json.loads(r.read())
 except Exception:return None
def query(expr):
 d=get("http://localhost:9090/api/v1/query?query="+urllib.parse.quote(expr));return d and d.get("data",{}).get("result",[]) or []
def title(n,text):print(f"\nSTEP {n} - {text}\n"+"="*72)
def main():
 p=argparse.ArgumentParser();p.add_argument("--quick",action="store_true");p.add_argument("--pause",action="store_true");p.add_argument("--step");p.add_argument("--from-results",action="store_true");p.add_argument("--no-color",action="store_true");p.add_argument("--real-email",action="store_true");a=p.parse_args();started=time.monotonic()
 if a.from_results:
  if not RESULT.exists():print("SAVED RESULTS: NOT MEASURED");return 1
  print("SAVED RESULTS");print(RESULT.read_text(encoding="utf-8"));return 0
 ok=True;title(0,"Preflight");targets=(get("http://localhost:9090/api/v1/targets") or {}).get("data",{}).get("activeTargets",[])
 for job,count in {"app":3,"worker":3,"rabbitmq":1,"inventory":1}.items():
  rows=[x for x in targets if x.get("labels",{}).get("job")==job and x.get("health")=="up"];print(f"{job:10} UP={len(rows)} EXPECTED={count}");ok &= len(rows)>=count
 print("Grafana: http://localhost:3000 | Dashboard: Trendova - Is the system fine?")
 title(1,"Dashboard evidence")
 for name,expr in {"requests_per_instance":"sum(rate(http_requests_total[1m])) by (instance)","p95":"histogram_quantile(0.95,sum(rate(http_request_duration_seconds_bucket[5m])) by (le))","5xx_percent":"100*sum(rate(http_requests_total{status=~\"5..\"}[1m]))/clamp_min(sum(rate(http_requests_total[1m])),0.001)","queue":"sum(rabbitmq_queue_messages_ready{queue=\"email.order_created\"})"}.items():
  rows=query(expr);print(f"{name:24} SERIES={len(rows)} VALUE={rows[0].get('value',[None,'NOT MEASURED'])[1] if rows else 'NOT MEASURED'}")
 title(2,"Alerts");print("Live fault injection is run by tests/req6/test_alerts_live.py; default receiver is Mailpit.")
 title(3,"Correlation trace");print("python scripts/trace.py <X-Correlation-ID>")
 title(4,"Data protection");ok &= subprocess.run([sys.executable,str(ROOT/"scripts/grep_secrets.py")]).returncode==0
 title(5,"JSON schema");print("ts level service instance event message correlation_id + context")
 if not a.quick:
  title(6,"Req6 pytest");cmd=["docker","compose","-p","trendova-req3","--profile","req4","--profile","test","--profile","obs","run","--rm","--no-deps","tester","tests/req6","-m","req6","-q","-s"];ok &= subprocess.run(cmd,cwd=ROOT).returncode==0
 elapsed=round(time.monotonic()-started,3);e={"source":"LIVE","runtime_seconds":elapsed,"result":"PASS" if ok else "FAIL"};RESULT.parent.mkdir(parents=True,exist_ok=True);RESULT.write_text(json.dumps(e,indent=2),encoding="utf-8")
 title(7,"Scoreboard");print(f"Monitoring stack | LIVE | {'PASS' if ok else 'FAIL'}");print(f"TOTAL_RUNTIME_SECONDS={elapsed}");print(f"OVERALL={'PASS' if ok else 'FAIL'}");return 0 if ok else 1
if __name__=="__main__":raise SystemExit(main())
