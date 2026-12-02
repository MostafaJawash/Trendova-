#!/usr/bin/env python3
"""Print a cross-container ASCII timeline for one correlation id (stdlib only)."""
import json, subprocess, sys
from datetime import datetime

PROJECT="trendova-req3"
def run(*args): return subprocess.run(args,text=True,encoding="utf-8",errors="replace",capture_output=True,check=False).stdout
def containers(): return [x for x in run("docker","ps","-a","--filter",f"label=com.docker.compose.project={PROJECT}","--format","{{.Names}}").splitlines() if x]
def records(cid):
    found=[]
    for container in containers():
        for raw in run("docker","logs","--timestamps",container).splitlines():
            start=raw.find("{")
            if start<0 or cid not in raw: continue
            try: item=json.loads(raw[start:])
            except ValueError: continue
            if item.get("correlation_id")!=cid: continue
            item["container"]=container;found.append(item)
    return sorted(found,key=lambda x:x.get("ts",""))
def main():
    if len(sys.argv)!=2: print("Usage: python scripts/trace.py <correlation_id>");return 2
    rows=records(sys.argv[1]);print("TS                       SERVICE    INSTANCE         EVENT                 STATUS DURATION_MS")
    print("-"*105)
    for x in rows: print(f"{x.get('ts','')[:24]:24} {x.get('service','')[:10]:10} {x.get('instance','')[:16]:16} {x.get('event','')[:21]:21} {str(x.get('status',''))[:6]:6} {str(x.get('duration_ms',''))[:11]}")
    print(f"TRACE_LINES={len(rows)}");return 0 if rows else 1
if __name__=="__main__": raise SystemExit(main())
