import json
import socket
import server
from tools_ondemand import browser_automation, context_memory, dns_lookup, network_probe, task_orchestrator


def test_dns_lookup_success(monkeypatch):
    def fake_getaddrinfo(host, port):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 0))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    out = dns_lookup("localhost")
    assert out["addresses"] == ["127.0.0.1"]


def test_network_probe_reachable(monkeypatch):
    class DummyConn:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(socket, "create_connection", lambda addr, timeout=3.0: DummyConn())
    out = network_probe("127.0.0.1", 5000, timeout=1.0)
    assert out["reachable"] is True
    assert out["port"] == 5000


def test_browser_automation_rejects_invalid_scheme():
    out = browser_automation("file:///etc/passwd")
    assert out["ok"] is False


def test_context_memory_and_orchestrator_with_rag():
    ctx = context_memory("rea_analyze curada", memory_fn=lambda q: server.tool_rag_search(q, top_k=2))
    parsed = json.loads(ctx)
    assert parsed["ok"] is True

    steps = [
        {"name": "rag", "cmd": "rag"},
        {"name": "fail", "cmd": "ERROR_STEP", "stop_on_error": True},
        {"name": "after", "cmd": "skip"},
    ]
    res = task_orchestrator(steps, lambda s: s["cmd"])
    assert len(res) == 2
