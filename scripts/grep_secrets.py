#!/usr/bin/env python3
"""Count secret occurrences in project container logs without printing values."""
import argparse, json, os, subprocess, time, urllib.request
from pathlib import Path
PROJECT="trendova-req3"
NAMES=("SECRET_KEY","SMTP_PASSWORD","DATABASE_PASSWORD","RABBITMQ_PASSWORD","PUSHER_SECRET")
def command(*args):
    result=subprocess.run(args,text=True,encoding="utf-8",errors="replace",capture_output=True,check=False)
    return result.stdout+result.stderr
def env_values():
    path=Path(__file__).resolve().parents[1]/".env";values={}
    if path.exists():
        for line in path.read_text(encoding="utf-8",errors="replace").splitlines():
            if line and not line.startswith("#") and "=" in line:
                key,value=line.split("=",1);values[key.strip()]=value.strip()
    return values
def exercise_auth():
    password="req6_Sentinel_Password_9461"
    email=f"req6_secret_{int(time.time())}@example.com"
    def post(path,payload,headers=None):
        request=urllib.request.Request("http://localhost:8000/api/v1"+path,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json",**(headers or {})})
        with urllib.request.urlopen(request,timeout=15) as response:return json.load(response)
    post("/auth/register",{"email":email,"name":"req6 secret test","password":password})
    token=post("/auth/login",{"email":email,"password":password})["access_token"]
    with urllib.request.urlopen(urllib.request.Request("http://localhost:8000/api/v1/auth/me",headers={"Authorization":"Bearer "+token}),timeout=15) as response:response.read()
    return [password,token,"Bearer "+token]
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--sentinel",action="append",default=[]);parser.add_argument("--exercise-auth",action="store_true");args=parser.parse_args()
    file_env=env_values();secrets=[v for v in (os.environ.get(n) or file_env.get(n,"") for n in NAMES) if len(v)>=4]+[x for x in args.sentinel if x]
    if args.exercise_auth:
        secrets.extend(exercise_auth());time.sleep(1);print("AUTH_EXERCISE=COMPLETED")
    containers=command("docker","ps","-a","--filter",f"label=com.docker.compose.project={PROJECT}","--format","{{.Names}}").splitlines()
    total=0
    print("CONTAINER                                      HITS")
    print("-"*55)
    for name in containers:
        logs=command("docker","logs",name);hits=sum(logs.count(secret) for secret in secrets);total+=hits;print(f"{name[:44]:44} {hits}")
    print(f"TOTAL_HITS={total}");return 0 if total==0 else 1
if __name__=="__main__": raise SystemExit(main())
