import os
import pytest
from req6_helpers import json_get
pytestmark=pytest.mark.req6
def test_rules_loaded_with_required_annotations():
    groups=json_get(os.getenv("PROMETHEUS_URL","http://prometheus:9090")+"/api/v1/rules")["data"]["groups"]
    rules=[r for g in groups for r in g["rules"]]
    names={r["name"] for r in rules};assert {"HighErrorRate","QueueBacklog","ServiceDown","DeadLetterGrowing"}<=names
    for rule in rules: assert rule["labels"].get("severity") and rule["annotations"].get("summary") and rule["annotations"].get("description")
