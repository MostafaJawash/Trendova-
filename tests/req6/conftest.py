import json, os, subprocess, sys, time, urllib.request
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

def get(url):
    with urllib.request.urlopen(url,timeout=10) as response:return response.status,response.headers,response.read().decode()
def json_get(url): return json.loads(get(url)[2])
def containers(service=None):
    filters=["--filter","label=com.docker.compose.project=trendova-req3"]
    if service:filters += ["--filter",f"label=com.docker.compose.service={service}"]
    out=subprocess.run(["docker","ps","-a",*filters,"--format","{{.Names}}"],capture_output=True,text=True,check=True).stdout
    return out.splitlines()
def logs(name): return subprocess.run(["docker","logs",name],capture_output=True,text=True,errors="replace").stdout
