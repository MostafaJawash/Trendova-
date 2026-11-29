import json
import pytest
from req6_helpers import containers, logs
pytestmark=pytest.mark.req6
def test_application_logs_are_json_schema():
    required={"ts","level","service","instance","event","message","correlation_id"}
    checked=set()
    for service in ("app","worker","inventory-service","nginx"):
        for name in containers(service):
            for line in logs(name).splitlines():
                if not line.startswith("{"):continue
                item=json.loads(line);assert required<=item.keys();checked.add(service);break
    print("JSON services",sorted(checked));assert checked=={"app","worker","inventory-service","nginx"}
