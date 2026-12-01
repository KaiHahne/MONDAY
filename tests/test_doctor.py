import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from foerderpilot.cli import main
from foerderpilot.config import load_config
from foerderpilot.doctor import run_doctor


class _OkHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b'{"ok": true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture()
def rest_server():
    srv = HTTPServer(("127.0.0.1", 0), _OkHandler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()
    t.join()


@pytest.fixture()
def project(tmp_path, monkeypatch):
    monkeypatch.delenv("FOERDERPILOT_LLM_API_KEY", raising=False)
    monkeypatch.delenv("FOERDERPILOT_WEB_TOKEN", raising=False)
    lake = tmp_path / "lake"
    lake.mkdir()
    (lake / "stammdaten.csv").write_text("firma,land\nX GmbH,DE\n", encoding="utf-8")
    programs = tmp_path / "programs"
    programs.mkdir()
    (programs / "p.json").write_text('{"id": "p", "name": "P"}', encoding="utf-8")
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        f"connectors:\n  - type: local\n    root: {lake}\nprograms_dir: {programs}\noutput_dir: {tmp_path / 'out'}\n",
        encoding="utf-8",
    )
    return cfg


def _rewrite_config(project: Path, extra_connectors: str) -> Path:
    text = project.read_text(encoding="utf-8")
    head, tail = text.split("programs_dir:", 1)
    project.write_text(head + extra_connectors + "programs_dir:" + tail, encoding="utf-8")
    return project


def test_doctor_local_ok_but_llm_missing(project, rest_server, monkeypatch):
    monkeypatch.setenv("REST_TOKEN", "abc")
    cfg = _rewrite_config(
        Path(project),
        f"  - type: rest\n    name: jira\n    preset: jira\n    base_url: {rest_server}\n"
        "    auth: {scheme: bearer, token: env:REST_TOKEN}\n",
    )
    report = run_doctor(load_config(cfg))
    by_if = {r["interface"]: r for r in report["checks"]}
    assert by_if["Data Lake lokal (local)"]["status"] == "ok"
    assert by_if["REST (jira, preset jira)"]["status"] == "ok"
    assert by_if["LLM-API (Research/Writer/Clarification)"]["status"] == "missing"
    assert by_if["Förderprogramm-Regeln"]["status"] == "ok"
    assert report["summary"]["missing"] >= 1


def test_doctor_sql_missing_env_and_rest_missing_auth(project):
    cfg = _rewrite_config(
        Path(project),
        "  - type: sql\n    name: hana\n    url: env:FOERDERPILOT_HANA_URL\n"
        "  - type: rest\n    name: outlook\n    preset: graph\n    base_url: https://graph.microsoft.com\n"
        "    auth: {scheme: bearer, token: env:GRAPH_TOKEN}\n",
    )
    report = run_doctor(load_config(cfg))
    by_if = {r["interface"]: r for r in report["checks"]}
    assert by_if["SQL (hana)"]["status"] == "missing"
    assert by_if["SQL (hana)"]["owner"] == "DBA-Ticket"
    assert by_if["REST (outlook, preset graph)"]["status"] == "missing"
    assert "GRAPH_TOKEN" in by_if["REST (outlook, preset graph)"]["detail"]


def test_cli_doctor(project, capsys):
    rc = main(["doctor", "--config", str(project)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "Schnittstellen-Readiness" in out and "LLM-API" in out
    capsys.readouterr()
    rc = main(["doctor", "--config", str(project), "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert "checks" in payload and "summary" in payload
