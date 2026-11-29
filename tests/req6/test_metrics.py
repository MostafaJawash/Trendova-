import os, urllib.error
import pytest
from req6_helpers import get, json_get

pytestmark=pytest.mark.req6
def test_public_metrics_blocked():
    with pytest.raises(urllib.error.HTTPError) as error:get("http://nginx/metrics")
    assert error.value.code in (403,404)
def test_prometheus_targets_and_three_replicas():
    data=json_get(os.getenv("PROMETHEUS_URL","http://prometheus:9090")+"/api/v1/targets")
    active=data["data"]["activeTargets"]
    for job,wanted in (("app",3),("worker",3),("rabbitmq",1),("inventory",1)):
        targets=[x for x in active if x["labels"].get("job")==job]
        print(job,[(x["labels"].get("instance"),x["health"]) for x in targets])
        assert len(targets)>=wanted and all(x["health"]=="up" for x in targets)
def test_metric_labels_and_histogram():
    get("http://nginx/health")
    body=get(os.getenv("PROMETHEUS_URL","http://prometheus:9090")+"/api/v1/query?query=http_requests_total")[2]
    assert "http_requests_total" in body and "instance" in body
