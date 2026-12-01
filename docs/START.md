# Erstlauf: Prozess starten & Schnittstellen klären

Ziel: in einem Nachmittag wissen, **welche Schnittstellen schon bereitstehen und welche erst etabliert
werden müssen** – und den ersten echten Lauf haben.

## 1. Doctor: Readiness-Check (zeigt die zu etablierenden Schnittstellen)

```bash
pip install -e ".[all,test,pdf]"
foerderpilot doctor --config config.yaml          # menschenlesbar
foerderpilot doctor --config config.yaml --json    # maschinenlesbar
```

Der Report listet pro Schnittstelle Status (`ok` / `missing` / `error`), Detail, nötige Aktion und **Owner**:

| Schnittstelle | Owner wenn „missing“ | Aktion |
|---|---|---|
| LLM-API (`FOERDERPILOT_LLM_API_KEY`) | du | Key beim Anbieter holen, exportieren |
| Web-UI-Token (`FOERDERPILOT_WEB_TOKEN`) | du | nur für `serve` nötig |
| Data Lake lokal (`local.root`) | du | Ordner anlegen, Stammdaten + Kennzahlen rein (CSV/JSON/Parquet) |
| SQL (HANA/Databricks) | **DBA** | read-only Ticket (Vorlage + GRANT-Beispiele in README „SQL-Connector“) |
| S3 | du / Cloud-Admin | Bucket + `AWS_*` Env-Creds |
| REST Jira | du | PAT + `env:JIRA_*` |
| REST Outlook/Graph, Power BI | **M365-Admin** | App-Registration + Admin-Consent (`Mail.Read`, `Dataset.Read.All`) |
| REST generic (Polarion/Planisware/Hebbia/Facton/Serdia) | du / jeweiliger Admin | API-Key + Base-URL + Pfade |
| Förderprogramm-Regeln (`programs/`) | du | `foerderpilot research` → Review, oder `import-programs`, oder Beispiel |
| PDF-Support (Research) | du | `pip install foerderpilot[pdf]` |
| Interner Wissensträger (Mail) | Fachbereich | `clarification.internal.email: env:…` |

## 2. Schnellster Start (nur lokale Schnittstellen, keine Admins nötig)

```bash
foerderpilot init --dir demo && cd demo
export FOERDERPILOT_LLM_API_KEY=...          # einzige Pflicht-Schnittstelle
cp -r ../examples/data_lake ./data_lake     # Beispiel-Lake
foerderpilot doctor --config config.yaml    # alles grün?
foerderpilot run --config config.yaml       # erster Lauf → out/
```

## 3. Förderprogramme reinholen

```bash
foerderpilot research --config config.yaml --levels bund,land --max-per-level 5
# Drafts reviewen (Kriterien/Formalismen/contact), dann:
mv programs/research/bund-*.json programs/
# Alternative ohne Web: foerderpilot import-programs --input export.csv --out programs/
```

## 4. Lauf + Lücken schließen (HITL siehe [HITL.md](HITL.md))

```bash
foerderpilot run --config config.yaml        # out/: catalog/profile/matches/gaps/evidence/coverage/emails/applications
# offene Felder/Unterlagen aus out/coverage.json klären:
#  - automatisch: REST-Quellen (GapSearch) bzw. SAP-Exporte via sap-guide → sap_exports/
#  - manuell: profile_overrides in config.yaml
# Mails reviewen (out/emails/*.md) und senden; Anträge reviewen (out/applications/*.md) und einreichen
foerderpilot serve --config config.yaml      # optional Web-UI (Token-Pflicht, 127.0.0.1:8000)
```

## Reihenfolge der Schnittstellen-Etablierung (empfohlen)

1. **LLM-Key** (du) – ohne geht weder Research noch Writer/Clarification.
2. **Lokaler Lake** (du) – sofort, keine Admins.
3. **Programme** via Research/Import (du) – damit das Matching Sinn ergibt.
4. **SQL/REST zu ERP & Co.** (DBA / M365-Admin / jeweilige Admins) – erst wenn der Lake Lücken hat (`coverage.json` zeigt „offen“).
5. **SAP-GUI-Pfad** (`sap-guide`) als admin-freier Fallback für Systeme ohne API.
6. **Mail-Schnittstelle** (Gmail-Draft/Send bzw. SMTP) + interner Wissensträger – für Klärungs-Mails.
7. **Antragsportal-Zugang** der Behörde – für die Einreichung (HITL 7).
