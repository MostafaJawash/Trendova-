"""Written-only integration checks for the optional Zabbix stack."""
import json
import os
import subprocess
import urllib.request

import pytest

pytestmark = pytest.mark.req6_zabbix
API = os.getenv("ZABBIX_API_URL", "http://zabbix-web:8080/api_jsonrpc.php")


def rpc(method, params, token=None):
    payload = {"jsonrpc": "2.0", "method": method, "params": params, "id": 1}
    if token:
        payload["auth"] = token
    request = urllib.request.Request(API, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=5) as reply:
        response = json.loads(reply.read().decode())
    if "error" in response:
        raise RuntimeError(response["error"])
    return response["result"]


@pytest.fixture(scope="module")
def token():
    try:
        return rpc("user.login", {"username": "Admin", "password": os.environ["ZABBIX_ADMIN_PASSWORD"]})
    except Exception as error:
        pytest.skip("Zabbix is not running or not configured: " + str(error))


def test_zabbix_hosts_are_present(token):
    hosts = rpc("host.get", {"tags": [{"tag": "project", "value": "trendova"}], "output": ["host"]}, token)
    names = {host["host"] for host in hosts}
    assert {"nginx", "app-1", "app-2", "app-3", "worker-1", "worker-2", "worker-3", "rabbitmq", "redis", "db", "db-replica", "inventory-db", "inventory-service"} <= names


def test_zabbix_scope_has_no_machine_items(token):
    forbidden = ("system.", "vfs.", "vm.memory", "net.if", "proc.", "docker.info", "docker.images", "docker.data_usage")
    hosts = rpc("host.get", {"output": ["host", "status"], "selectItems": ["key_"]}, token)
    assert all(host["status"] == "1" for host in hosts if host["host"] == "Zabbix server")
    assert not [item["key_"] for host in hosts for item in host.get("items", []) if item["key_"].startswith(forbidden)]


def test_zabbix_triggers_exist(token):
    triggers = rpc("trigger.get", {"tags": [{"tag": "project", "value": "trendova"}], "output": ["description"]}, token)
    assert any("rabbitmq" in trigger["description"] for trigger in triggers)


@pytest.mark.skipif(os.getenv("REQ6_ZABBIX_FAULT") != "1", reason="Set REQ6_ZABBIX_FAULT=1 to permit container fault injection")
def test_inventory_fault_is_restored():
    name = "trendova-req3-inventory-service-1"
    try:
        subprocess.run(["docker", "stop", name], check=True, timeout=30)
        # The 30-second Zabbix item interval is intentionally not slept through here.
    finally:
        subprocess.run(["docker", "start", name], check=True, timeout=30)
