from __future__ import annotations

import importlib
import os
from pathlib import Path
from typing import Any

LAKE_EXTS = {".csv", ".json", ".jsonl", ".parquet"}


def _env_present(ref: Any) -> bool:
    """'env:VAR' -> ist die Umgebungsvariable gesetzt? Klartext -> gesetzt."""
    text = str(ref or "").strip()
    if text.startswith("env:"):
        return bool(os.environ.get(text[4:].strip()))
    return bool(text)


def _row(interface: str, status: str, detail: str, action: str, owner: str) -> dict[str, str]:
    return {"interface": interface, "status": status, "detail": detail, "action": action, "owner": owner}


def _check_env_keys() -> list[dict[str, str]]:
    rows = []
    llm = os.environ.get("FOERDERPILOT_LLM_API_KEY", "")
    rows.append(
        _row(
            "LLM-API (Research/Writer/Clarification)",
            "ok" if llm else "missing",
            f"FOERDERPILOT_LLM_API_KEY {'gesetzt' if llm else ' fehlt'}; Base/Model: "
            f"{os.environ.get('FOERDERPILOT_LLM_BASE_URL', 'default(openai)')} / {os.environ.get('FOERDERPILOT_LLM_MODEL', 'default')}",
            "export FOERDERPILOT_LLM_API_KEY=... (Key beim Anbieter holen, nie committen)",
            "du",
        )
    )
    web = os.environ.get("FOERDERPILOT_WEB_TOKEN", "")
    rows.append(
        _row(
            "Web-UI-Token (serve)",
            "ok" if web else "missing",
            "FOERDERPILOT_WEB_TOKEN " + ("gesetzt" if web else "fehlt (nur für 'serve' nötig)"),
            "export FOERDERPILOT_WEB_TOKEN=<zufaellig>",
            "du",
        )
    )
    return rows


def _check_connector(cfg: dict[str, Any]) -> dict[str, str]:
    ctype = str(cfg.get("type", ""))
    name = str(cfg.get("name", ctype))
    if ctype == "local":
        root = Path(str(cfg.get("root", "")))
        if not root.exists():
            return _row(f"Data Lake lokal ({name})", "missing", f"root {root} existiert nicht", "root anlegen + Dateien reinlegen (csv/json/parquet)", "du")
        n = sum(1 for p in root.rglob("*") if p.suffix.lower() in LAKE_EXTS)
        return _row(
            f"Data Lake lokal ({name})",
            "ok" if n else "empty",
            f"{root}: {n} Dateien ({', '.join(sorted(LAKE_EXTS))})",
            "Stammdaten + Kennzahlen reinlegen (siehe README Data-Lake-Abschnitt)" if not n else "bereit",
            "du",
        )
    if ctype == "sql":
        url = str(cfg.get("url", ""))
        if not _env_present(url):
            return _row(f"SQL ({name})", "missing", "url fehlt oder env:VAR nicht gesetzt", "DB-URL als env:FOERDERPILOT_..._URL setzen (siehe README Berechtigungs-Pfad)", "DBA-Ticket")
        scheme = url.split(":", 1)[0]
        driver = "hdbcli" if "hana" in url else ("databricks.sql" if "databricks" in url else None)
        if driver:
            try:
                importlib.import_module(driver)
                drv = "ok"
            except ImportError:
                drv = f"fehlt (pip install {driver})"
        else:
            drv = "sqlalchemy"
        return _row(
            f"SQL ({name})",
            "ok" if drv == "ok" or drv == "sqlalchemy" else "missing",
            f"Scheme {scheme}, Treiber {drv}; Verbindungstest beim ersten 'run'",
            "read-only Account + SELECT/CATALOG READ beantragen (DBA-Ticket, Vorlage in README)",
            "DBA",
        )
    if ctype == "s3":
        try:
            importlib.import_module("boto3")
            boto = "ok"
        except ImportError:
            boto = "fehlt (pip install foerderpilot[s3])"
        bucket = bool(cfg.get("bucket"))
        creds = any(os.environ.get(k) for k in ("AWS_ACCESS_KEY_ID", "AWS_PROFILE", "FOERDERPILOT_S3_ACCESS_KEY"))
        status = "ok" if (bucket and boto == "ok" and creds) else ("missing" if not (bucket and creds) else "error")
        return _row(
            f"S3 ({name})",
            status,
            f"bucket={'ja' if bucket else 'nein'}, boto3={boto}, AWS-Creds={'ja' if creds else 'nein'}",
            "Bucket anlegen + IAM-Creds als AWS_* Env setzen",
            "du / Cloud-Admin",
        )
    if ctype == "rest":
        base = str(cfg.get("base_url", ""))
        if not _env_present(base):
            return _row(f"REST ({name})", "missing", "base_url fehlt oder env:VAR nicht gesetzt", "base_url + auth-Token (env:) setzen, siehe presets.py", "du / IT")
        auth = cfg.get("auth") or {}
        missing_auth = [
            str(v)[4:].strip() if str(v).startswith("env:") else k
            for k, v in auth.items()
            if k != "scheme" and not _env_present(v)
        ]
        preset = str(cfg.get("preset", "generic"))
        if missing_auth:
            return _row(f"REST ({name}, preset {preset})", "missing", f"Auth-Env fehlt: {', '.join(missing_auth)}", "Token als Env-Variable setzen (nie in Config)", "du / IT-Admin (App-Consent)")
        # schneller Erreichbarkeitstest (ohne robots, ohne Retry)
        from foerderpilot.util.http import HttpFetcher

        http = HttpFetcher(respect_robots=False, crawl_delay=0, max_retries=0, timeout=5)
        try:
            http.get_bytes(base)
            reach = "erreichbar"
            status = "ok"
        except RuntimeError as exc:
            reach = str(exc)
            status = "error"
        return _row(
            f"REST ({name}, preset {preset})",
            status,
            f"base_url gesetzt, Auth-Env ok, Erreichbarkeit: {reach}",
            "bei 'error': Netzwerk/VPN/Firewall prüfen",
            "du / IT",
        )
    return _row(f"Connector ({name})", "error", f"unbekannter type {ctype!r}", "type: local|sql|s3|rest", "du")


def run_doctor(config: dict[str, Any]) -> dict[str, Any]:
    """Readiness-Report: welche Schnittstellen sind bereit, welche müssen erst etabliert werden."""
    rows: list[dict[str, str]] = []
    rows += _check_env_keys()
    for conn in config.get("connectors", []):
        rows.append(_check_connector(dict(conn)))
    programs_dir = Path(str(config.get("programs_dir", "programs")))
    if programs_dir.exists():
        n = len(list(programs_dir.glob("*.json"))) + len(list(programs_dir.glob("*.yaml")))
        research = programs_dir / "research"
        n_drafts = len(list(research.glob("*.json"))) - 1 if research.exists() else 0  # report abziehen
        rows.append(
            _row(
                "Förderprogramm-Regeln",
                "ok" if n else "missing",
                f"{programs_dir}: {n} aktive Regeln, {max(n_drafts, 0)} Research-Drafts",
                "foerderpilot research + Review, oder import-programs, oder Beispiel kopieren",
                "du",
            )
        )
    else:
        rows.append(_row("Förderprogramm-Regeln", "missing", f"{programs_dir} existiert nicht", "foerderpilot init oder research", "du"))
    out_dir = Path(str(config.get("output_dir", "out")))
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        probe = out_dir / ".doctor-probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        rows.append(_row("Output-Verzeichnis", "ok", str(out_dir), "bereit", "du"))
    except OSError as exc:
        rows.append(_row("Output-Verzeichnis", "error", str(exc), "Schreibrechte prüfen", "du"))
    try:
        importlib.import_module("pypdf")
        rows.append(_row("PDF-Support (Research)", "ok", "pypdf installiert", "bereit", "du"))
    except ImportError:
        rows.append(_row("PDF-Support (Research)", "missing", "pypdf fehlt", "pip install foerderpilot[pdf]", "du"))
    internal = (config.get("clarification") or {}).get("internal") or {}
    if internal.get("email"):
        rows.append(
            _row(
                "Interner Wissensträger (Mail)",
                "ok" if _env_present(internal["email"]) else "missing",
                f"clarification.internal.email: {internal['email']}",
                "Env-Variable setzen (z. B. env:FOERDERPILOT_INTERNAL_CONTACT)",
                "Fachbereich",
            )
        )
    summary = {
        "ok": sum(1 for r in rows if r["status"] == "ok"),
        "missing": sum(1 for r in rows if r["status"] in ("missing", "empty")),
        "error": sum(1 for r in rows if r["status"] == "error"),
        "total": len(rows),
    }
    return {"checks": rows, "summary": summary}
