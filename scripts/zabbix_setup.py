#!/usr/bin/env python3
"""Idempotent, read-only Trendova Zabbix provisioning (Python stdlib only)."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any

API_URL = os.getenv("ZABBIX_API_URL", "http://localhost:8080/api_jsonrpc.php")
TAG = {"tag": "project", "value": "trendova"}
REQ_TAG = {"tag": "requirement", "value": "req6"}
QUEUE_LIMIT = 20
FORBIDDEN = ("system.", "vfs.", "vm.memory", "net.if", "proc.", "docker.info", "docker.images", "docker.data_usage")


def load_local_env() -> None:
    """Load simple KEY=VALUE pairs without overriding a supplied environment."""
    try:
        lines = open(".env", encoding="utf-8").read().splitlines()
    except FileNotFoundError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip("'").strip('"')
        if key:
            os.environ.setdefault(key, value)


class Api:
    def __init__(self) -> None:
        self.token: str | None = None
        self.request_id = 0

    def call(self, method: str, params: dict[str, Any] | list[Any]) -> Any:
        self.request_id += 1
        body: dict[str, Any] = {"jsonrpc": "2.0", "method": method, "params": params, "id": self.request_id}
        if self.token:
            body["auth"] = self.token
        request = urllib.request.Request(API_URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                reply = json.loads(response.read().decode())
        except urllib.error.URLError as error:
            raise RuntimeError("Zabbix API is unavailable: " + str(error.reason)) from error
        if "error" in reply:
            raise RuntimeError(method + " failed: " + reply["error"].get("data", "unknown error"))
        return reply["result"]

    def wait(self) -> None:
        for _ in range(60):
            try:
                self.call("apiinfo.version", [])
                return
            except RuntimeError:
                time.sleep(2)
        raise RuntimeError("Zabbix API did not become available")


def getenv_required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError("Missing required environment variable: " + name)
    return value


def owned_filter() -> dict[str, Any]:
    return {"tags": [TAG], "evaltype": 0}


def first_or_none(values: list[dict[str, Any]]) -> dict[str, Any] | None:
    return values[0] if values else None


def get_group(api: Api) -> str:
    result = api.call("hostgroup.get", {"filter": {"name": ["Trendova"]}})
    if result:
        return result[0]["groupid"]
    return api.call("hostgroup.create", {"name": "Trendova"})["groupids"][0]


def disable_default_server(api: Api) -> None:
    servers = api.call("host.get", {"filter": {"host": ["Zabbix server"]}, "output": ["hostid"], "selectParentTemplates": ["templateid"]})
    if not servers:
        print("Default host Zabbix server was not found")
        return
    host = servers[0]
    clear_templates = [{"templateid": template["templateid"]} for template in host.get("parentTemplates", [])]
    payload: dict[str, Any] = {"hostid": host["hostid"], "status": 1}
    if clear_templates:
        payload["templates_clear"] = clear_templates
    api.call("host.update", payload)
    print("Disabled default host Zabbix server and cleared " + str(len(clear_templates)) + " linked templates")

def delete_default_server(api: Api) -> None:
    servers = api.call("host.get", {"filter": {"host": ["Zabbix server"]}, "output": ["hostid"]})
    if not servers:
        print("Default host Zabbix server is already absent")
        return
    api.call("host.delete", [servers[0]["hostid"]])
    print("Deleted default host Zabbix server by explicit request")


def login(api: Api) -> None:
    desired = getenv_required("ZABBIX_ADMIN_PASSWORD")
    try:
        api.token = None
        api.token = api.call("user.login", {"username": "Admin", "password": desired})
    except RuntimeError:
        api.token = None
        api.token = api.call("user.login", {"username": "Admin", "password": "zabbix"})
        users = api.call("user.get", {"filter": {"username": ["Admin"]}})
        api.call("user.update", {"userid": users[0]["userid"], "passwd": desired, "current_passwd": "zabbix"})
        api.token = None
        api.token = api.call("user.login", {"username": "Admin", "password": desired})
        print("Changed the initial Admin password")
    guests = api.call("user.get", {"filter": {"username": ["guest"]}, "output": ["userid", "users_status"], "selectUsrgrps": ["usrgrpid"]})
    if guests:
        guest = guests[0]
        if guest.get("users_status") == "1":
            print("Guest user is already disabled")
        else:
            disabled = api.call("usergroup.get", {"filter": {"name": ["Disabled"]}, "output": ["usrgrpid"]})
            groups = list(guest.get("usrgrps", []))
            if disabled and disabled[0]["usrgrpid"] not in {group["usrgrpid"] for group in groups}:
                groups.append({"usrgrpid": disabled[0]["usrgrpid"]})
            api.call("user.update", {"userid": guest["userid"], "usrgrps": groups})
            print("Disabled guest user through the Disabled group")


def ensure_host(api: Api, groupid: str, name: str) -> str:
    found = api.call("host.get", {"filter": {"host": [name]}, "output": ["hostid"]})
    payload = {"host": name, "name": name, "groups": [{"groupid": groupid}], "status": 0, "tags": [TAG, REQ_TAG], "templates": []}
    if found:
        payload["hostid"] = found[0]["hostid"]
        api.call("host.update", payload)
        return found[0]["hostid"]
    return api.call("host.create", payload)["hostids"][0]


def ensure_item(api: Api, hostid: str, name: str, key: str, item_type: int, delay: str, **extra: Any) -> str:
    found = api.call("item.get", {"hostids": [hostid], "filter": {"key_": [key]}, "output": ["itemid"]})
    payload: dict[str, Any] = {"hostid": hostid, "name": name, "key_": key, "type": item_type, "value_type": 3, "delay": delay, "tags": [TAG, REQ_TAG]}
    payload.update(extra)
    if found:
        payload["itemid"] = found[0]["itemid"]
        update_payload = {key: value for key, value in payload.items() if key != "hostid"}
        api.call("item.update", update_payload)
        return found[0]["itemid"]
    return api.call("item.create", payload)["itemids"][0]


def ensure_trigger(api: Api, name: str, expression: str, priority: int) -> None:
    found = api.call("trigger.get", {"filter": {"description": [name]}, "output": ["triggerid"]})
    payload = {"description": name, "expression": expression, "priority": priority, "manual_close": 0, "tags": [TAG, REQ_TAG]}
    try:
        if found:
            api.call("trigger.delete", [found[0]["triggerid"]])
        api.call("trigger.create", payload)
    except RuntimeError as error:
        print("Trigger NOT VERIFIED " + name + ": " + str(error))


def ensure_dashboard(api: Api) -> None:
    """Create only a small API-supported overview; graphs remain manual if needed."""
    found = api.call("dashboard.get", {"filter": {"name": ["Trendova overview"]}, "output": ["dashboardid"]})
    if found:
        return
    api.call("dashboard.create", {"name": "Trendova overview", "pages": [{"name": "Overview", "display_period": 30, "widgets": [{"type": "problems", "name": "Trendova problems", "x": 0, "y": 0, "width": 24, "height": 8, "fields": [{"type": 0, "name": "show", "value": "1"}]}]}]})


def ensure_notifications(api: Api) -> None:
    """Provision tagged notifications without exposing password values in output."""
    recipient = os.getenv("ALERT_EMAIL_TO", "")
    if not recipient:
        print("Notification provisioning skipped: ALERT_EMAIL_TO is not set")
        return
    media = api.call("mediatype.get", {"filter": {"name": ["Trendova email"]}, "output": ["mediatypeid"]})
    if not media:
        mode = os.getenv("ZABBIX_ALERT_MODE", "mailpit")
        smtp_server = "mailpit" if mode == "mailpit" else os.getenv("SMTP_HOST", "")
        smtp_port = "1025" if mode == "mailpit" else os.getenv("SMTP_PORT", "587")
        if not smtp_server:
            print("Notification provisioning skipped: SMTP_HOST is not set")
            return
        media = api.call("mediatype.create", {"name": "Trendova email", "type": 0, "smtp_server": smtp_server, "smtp_port": smtp_port, "smtp_helo": "trendova", "smtp_email": os.getenv("SMTP_FROM_EMAIL", "alerts@trendova.local"), "smtp_security": 1 if mode == "real" and os.getenv("SMTP_SSL", "false").lower() == "true" else 0, "message_format": 0})
        mediaid = media["mediatypeids"][0]
    else:
        mediaid = media[0]["mediatypeid"]
    actions = api.call("action.get", {"filter": {"name": ["Trendova problems"]}, "output": ["actionid"]})
    if not actions:
        api.call("action.create", {"name": "Trendova problems", "eventsource": 0, "status": 0, "filter": {"evaltype": 0, "conditions": [{"conditiontype": 4, "operator": 5, "value": "2"}]}, "operations": [{"operationtype": 0, "opmessage": {"default_msg": 1, "mediatypeid": mediaid}, "opmessage_usr": [{"userid": "1"}]}], "recovery_operations": [{"operationtype": 0, "opmessage": {"default_msg": 1, "mediatypeid": mediaid}, "opmessage_usr": [{"userid": "1"}]}]})


def remove_legacy_items(api: Api, hostid: str) -> None:
    items = api.call("item.get", {"hostids": [hostid], "output": ["itemid", "key_"]})
    old = [item["itemid"] for item in items if item["key_"].startswith("trendova.http[") or item["key_"].startswith("trendova.rabbitmq.")]
    if old:
        api.call("item.delete", old)


def ensure_http(api: Api, hostid: str, host: str, url: str, extra: dict[str, Any] | None = None) -> str:
    key = "trendova.http.status[" + host + "]"
    options: dict[str, Any] = {"url": url, "status_codes": "200", "request_method": 0, "retrieve_mode": 0, "timeout": "10s"}
    if extra:
        options.update(extra)
    return ensure_item(api, hostid, "HTTP status " + host, key, 19, "30s", value_type=4, **options)


def ensure_tcp(api: Api, hostid: str, host: str, port: int) -> str:
    key = "net.tcp.service[tcp," + host + "," + str(port) + "]"
    return ensure_item(api, hostid, "TCP " + host + ":" + str(port), key, 3, "30s")


def provision(api: Api, socket_on: bool) -> None:
    groupid = get_group(api)
    http_hosts = [("nginx", "nginx", 80, "/nginx-health"), ("app-1", "trendova-req3-app-1", 8000, "/health"), ("app-2", "trendova-req3-app-2", 8000, "/health"), ("app-3", "trendova-req3-app-3", 8000, "/health"), ("mailpit", "mailpit", 8025, "/"), ("prometheus", "prometheus", 9090, "/-/healthy"), ("alertmanager", "alertmanager", 9093, "/-/healthy"), ("grafana", "grafana", 3000, "/api/health"), ("loki", "loki", 3100, "/ready")]
    tcp_hosts = [("worker-1", "trendova-req3-worker-1", 9100), ("worker-2", "trendova-req3-worker-2", 9100), ("worker-3", "trendova-req3-worker-3", 9100), ("redis", "redis", 6379), ("db", "db", 3306), ("db-replica", "db-replica", 3306), ("inventory-db", "inventory-db", 5432), ("inventory-service", "inventory-service", 50051), ("soketi", "soketi", 6001)]
    for name, target, port, path in http_hosts:
        hostid = ensure_host(api, groupid, name)
        remove_legacy_items(api, hostid)
        key = ensure_http(api, hostid, name, "http://" + target + ":" + str(port) + path)
        ensure_item(api, hostid, "HTTP response time " + name, "web.page.perf[" + target + "," + path + "," + str(port) + "]", 3, "30s", value_type=0, units="s")
        ensure_trigger(api, name + ": HTTP unavailable", "nodata(/" + name + "/" + "trendova.http.status[" + name + "],2m)=1", 4)
    for name, target, port in tcp_hosts:
        hostid = ensure_host(api, groupid, name)
        key = ensure_tcp(api, hostid, target, port)
        ensure_trigger(api, name + ": TCP unavailable", "max(/" + name + "/" + key + ",2m)=0", 4)
    rabbit = ensure_host(api, groupid, "rabbitmq")
    rabbit_user = os.getenv("RABBITMQ_USER", os.getenv("RABBITMQ_DEFAULT_USER", ""))
    rabbit_password = os.getenv("RABBITMQ_PASSWORD", os.getenv("RABBITMQ_DEFAULT_PASS", ""))
    api.call("host.update", {"hostid": rabbit, "macros": [{"macro": "{$RABBITMQ_USER}", "value": rabbit_user}, {"macro": "{$RABBITMQ_PASSWORD}", "value": rabbit_password, "type": 1}]})
    remove_legacy_items(api, rabbit)
    rabbit_opts = {"authtype": 1, "username": "{$RABBITMQ_USER}", "password": "{$RABBITMQ_PASSWORD}"}
    ensure_http(api, rabbit, "rabbitmq", "http://rabbitmq:15672/api/overview", rabbit_opts)
    for queue in ("email.order_created", "email.dead"):
        encoded = queue.replace(".", "%2E")
        ensure_http(api, rabbit, "rabbitmq-" + queue, "http://rabbitmq:15672/api/queues/%2F/" + encoded, rabbit_opts)
    ensure_trigger(api, "rabbitmq: API unavailable", "nodata(/rabbitmq/trendova.http.status[rabbitmq],2m)=1", 4)
    if socket_on:
        docker = ensure_host(api, groupid, "trendova-docker-readonly")
        for service in ("nginx", "app", "worker", "rabbitmq", "redis", "db", "db-replica", "inventory-db", "inventory-service", "mailpit", "soketi", "prometheus", "alertmanager", "grafana", "loki"):
            ensure_item(api, docker, "Docker state " + service, "docker.container.state[" + service + "]", 7, "30s")
            ensure_item(api, docker, "Docker restarts " + service, "docker.container.restart_count[" + service + "]", 3, "60s")
    ensure_dashboard(api)
    ensure_notifications(api)
    print("Provisioned Trendova read-only hosts, items and triggers")


def verify_scope(api: Api) -> int:
    bad: list[str] = []
    hosts = api.call("host.get", {"output": ["hostid", "host", "status"], "selectItems": ["key_"]})
    for host in hosts:
        if host["host"] == "Zabbix server" and host["status"] != "1":
            bad.append("Zabbix server is enabled")
        for item in host.get("items", []):
            if item["key_"].startswith(FORBIDDEN):
                bad.append(host["host"] + ": " + item["key_"])
    for host in hosts:
        keys = sorted(item["key_"] for item in host.get("items", []))
        print(host["host"] + " | " + (", ".join(keys) if keys else "no items"))
    if bad:
        print("SCOPE FAILED: " + "; ".join(bad))
        return 1
    print("SCOPE OK: no machine-level items and Zabbix server is disabled")
    return 0


def status(api: Api) -> int:
    hosts = api.call("host.get", {"tags": [TAG], "output": ["host", "hostid"]})
    problems = api.call("problem.get", {"tags": [TAG], "recent": True, "output": ["name", "severity"]})
    now = int(time.time())
    print("HOST | AVAILABILITY | AGE_SECONDS | ACTIVE_PROBLEMS | MAIN_ITEM")
    for host in sorted(hosts, key=lambda row: row["host"]):
        items = api.call("item.get", {"hostids": [host["hostid"]], "search": {"key_": "trendova.http.status[" + host["host"] + "]"}, "output": ["key_", "state", "lastclock", "error"]})
        if not items:
            items = api.call("item.get", {"hostids": [host["hostid"]], "search": {"key_": "net.tcp.service["}, "output": ["key_", "state", "lastclock", "error"]})
        item = items[0] if items else None
        if not item or item.get("lastclock", "0") == "0":
            availability, age, item_text = "UNKNOWN", "-", item["error"] if item else "no main item"
        else:
            age = str(max(0, now - int(item["lastclock"])))
            availability = "UP" if item.get("state") == "0" else "DOWN"
            item_text = item["key_"] if availability == "UP" else item.get("error", item["key_"])
        count = sum(1 for problem in problems if host["host"] in problem["name"])
        print(host["host"] + " | " + availability + " | " + age + " | " + str(count) + " | " + item_text)
    return 0


def main() -> int:
    load_local_env()
    parser = argparse.ArgumentParser()
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--verify-scope", action="store_true")
    parser.add_argument("--delete-default-host", action="store_true")
    parser.add_argument("--with-db-users", action="store_true", help="Reserved; disabled by default and never writes databases.")
    args = parser.parse_args()
    if args.with_db_users:
        print("--with-db-users is intentionally not implemented by this read-only script")
        return 2
    api = Api()
    api.wait()
    login(api)
    if args.delete_default_host:
        delete_default_server(api)
        return 0
    if args.status:
        return status(api)
    if args.verify_scope:
        return verify_scope(api)
    disable_default_server(api)
    provision(api, os.getenv("ZABBIX_DOCKER_SOCKET", "on").lower() == "on")
    return verify_scope(api)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as error:
        print("ERROR: " + str(error), file=sys.stderr)
        raise SystemExit(1)
