import os,subprocess,time,urllib.parse
import pytest
from req6_helpers import containers,json_get
pytestmark=pytest.mark.req6
PROM=os.getenv("PROMETHEUS_URL","http://prometheus:9090")
def firing():
    expr='ALERTS{alertname="ServiceDown",alertstate="firing"}'
    return json_get(PROM+"/api/v1/query?query="+urllib.parse.quote(expr))["data"]["result"]
def wait_for(predicate,seconds):
    started=time.monotonic()
    while time.monotonic()-started<seconds:
        if predicate():return round(time.monotonic()-started,3)
        time.sleep(5)
    raise AssertionError(f"condition did not change within {seconds}s")
def test_service_down_fires_notifies_and_restores():
    name=containers("inventory-service")[0];fired=None
    try:
        subprocess.run(["docker","stop","-t","10",name],check=True,capture_output=True)
        fired=wait_for(lambda:bool(firing()),90);print("ServiceDown time_to_fire_seconds",fired)
        messages=json_get("http://mailpit:8025/api/v1/messages")
        assert (messages.get("total") if isinstance(messages,dict) else len(messages))>=1
    finally:
        subprocess.run(["docker","start",name],check=False,capture_output=True)
        resolved=wait_for(lambda:not firing(),120);print("ServiceDown time_to_resolve_seconds",resolved)
    assert fired is not None
