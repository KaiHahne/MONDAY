# Stack-Kontext „kiki“ (Mac mini 2011, OCLP Monterey) – wie foerderpilot hier läuft

Gilt für alle Befehle/Executions auf diesem Stack. Quelle: Stack-Notizen des Projekts kiki.

## Harte Constraints

- Mac mini Mid 2011 (Macmini5,2), i7-2620M Sandy Bridge: **AVX1, kein AVX2**, Intel HD 3000 (kein Metal), 16 GB DDR3
- macOS 12.7.x Monterey via OCLP 2.4.1 (Update-Freeze: kein OS-/OCLP-/brew-Upgrade)
- System-Python 3.14.3 nicht anfassen; foerderpilot braucht Python >= 3.10 -> **uv-Python 3.12 venv**
- foerderpilot ist stdlib/pandas/urllib-basiert, keine AVX2/Metal-Anforderungen; alle Deps (pandas, numpy, pyarrow, boto3, SQLAlchemy, pypdf, pytest) sind prebuilt cp312 macOS-x86_64-Wheels (SSE4.2-Basis, Sandy-Bridge-safe), kein Kompilieren
- **hdbcli gibt es nicht für macOS** -> SQL-Connector nach SAP HANA läuft nicht auf dem Mac; stattdessen `sap-guide` + `sap_exports/`-Intake oder REST-Presets (Jira/Graph/PowerBI/generic), Databricks-SQL ginge
- HTTPS aus reinem Python braucht `SSL_CERT_FILE="$(python -m certifi)"` (venv-eigenes certifi; urllib respektiert SSL_CERT_FILE)
- Secrets nie inline/nie .env: macOS Keychain (`security find-generic-password -s <service> -w`)
- LLM über lokalen LiteLLM-Proxy 127.0.0.1:4000 (Alias-Modelle; `local`/kiki zu langsam für Extraktion: ~3 tok/s, max_tokens nie < 1024; `temperature` wird vom Proxy gedroppt)
- Terminal-Disziplin: ein Befehl pro Schritt, keine `#`-Kommentarzeilen in Blöcken (zsh interaktiv), Pfade mit Leerzeichen quoten

## Runbook foerderpilot auf diesem Stack (Reihenfolge)

1. `uv --version` -> `uv 0.x.y`
2. `git clone https://github.com/KaiHahne/MONDAY.git ~/projects/foerderpilot`
3. `cd ~/projects/foerderpilot`
4. `uv venv --python 3.12 .venv --seed`
5. `source .venv/bin/activate`
6. `uv pip install -e ".[all,test,pdf]" certifi`
7. `export SSL_CERT_FILE="$(python -m certifi)"` + `export REQUESTS_CA_BUNDLE="$SSL_CERT_FILE"`
8. `ltsbg` (LiteLLM-Proxy starten; Log `~/.kaoi/litellm/proxy.log`; Ports prüfen: `lsof -i :4000`)
9. Key einmalig in Keychain: `security add-generic-password -s litellm-proxy -a kiki -w <master_key>` (Key nie inline tippern), dann `export FOERDERPILOT_LLM_API_KEY="$(security find-generic-password -s litellm-proxy -w)"`
10. `export FOERDERPILOT_LLM_BASE_URL=http://127.0.0.1:4000/v1`
11. `export FOERDERPILOT_LLM_MODEL=medium` (oder `reason`/`code`; nicht `local` für Research/Writer)
12. `foerderpilot doctor --config examples/config.yaml`
13. `foerderpilot run --config examples/config.yaml` -> `examples/out/`
14. `pytest -q` -> 70 passed

## Hinweise

- Research ins Internet (DDG + Behörden-Seiten/PDFs) geht über urllib + SSL_CERT_FILE; robots/crawl_delay sind eingebaut
- Web-UI lokal: `export FOERDERPILOT_WEB_TOKEN=...` (Keychain), `foerderpilot serve --config examples/config.yaml` -> http://127.0.0.1:8000
- LLM-Client (`foerderpilot/llm/client.py`) ist reines urllib, OpenAI-kompatibel -> passt direkt auf den LiteLLM-Proxy; `max_tokens` 3000/4000 (>1024, ok für reason-Modelle)
