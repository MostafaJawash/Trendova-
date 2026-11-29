import json, os, urllib.parse
import pytest
from req6_helpers import get, json_get
pytestmark=pytest.mark.req6
def test_grafana_and_datasources():
    base=os.getenv("GRAFANA_URL","http://grafana:3000")
    assert json_get(base+"/api/health")["database"]=="ok"
    dashboard=json_get(base+"/api/dashboards/uid/trendova-observability")["dashboard"]
    assert len(dashboard["panels"])==7
    prom=os.getenv("PROMETHEUS_URL","http://prometheus:9090")
    for panel in dashboard["panels"]:
        for target in panel.get("targets",[]):
            expr=target.get("expr","").replace('$instance','.*')
            result=json_get(prom+"/api/v1/query?query="+urllib.parse.quote(expr))["data"]["result"]
            print(panel["title"],target["refId"],"series",len(result))
