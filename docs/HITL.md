# Human-in-the-Loop (HITL) entlang des Förderprogramm-Prozesses

Welche **menschlichen Aufgaben** wo im Prozess anfallen – und welche **Schnittstellenfunktion** sie jeweils erfüllen.
Der Agent macht alles Automatisierbare selbst; der Mensch ist an genau den Stellen nötig, wo das Tool
keine Berechtigung, kein Wissen oder keine Rechtsverbindlichkeit hat.

## Chart

```mermaid
flowchart LR
    subgraph P0["0 Setup & Berechtigungen"]
        A["foerderpilot init / config.yaml"] --> H1(["🧑 HITL 1: Env-Keys setzen<br/>LLM-Key, Web-Token, DB-URL, REST-Tokens<br/>Schnittstelle: Tool ↔ LLM / Web / DB / M365 / Jira (Auth)"])
        H1 --> H2(["🧑 HITL 2: Zugriffe beantragen<br/>DBA-Ticket read-only SQL, Jira-PAT,<br/>Graph-App-Consent<br/>Schnittstelle: Tool ↔ ERP(HANA) / Jira / Outlook / Power BI (Berechtigung)"])
    end

    subgraph P1["1 Research Förderprogramme"]
        H2 --> R["foerderpilot research<br/>Ebenen eu/bund/land/gemeinde, Multi-Hop PDF, robots/Delay"]
        R --> D["programs/research/*.json Drafts<br/>+ research-report.json (manual-Liste)"]
        D --> H3(["🧑 HITL 3: Drafts reviewen & freigeben<br/>Kriterien/Formalismen/contact prüfen,<br/>manual-Liste abarbeiten, mv nach programs/<br/>Schnittstelle: Förderquellen (Web/PDF/Portale) ↔ Regelwerk"])
    end

    subgraph P2["2 Unternehmensdaten einsammeln"]
        H3 --> E["foerderpilot run: Explorer liest<br/>local / SQL / S3 / REST → catalog + profile"]
        E --> H4(["🧑 HITL 4: SAP-GUI-Extraktion bei Lücken<br/>foerderpilot sap-guide (TCode/Menü/Export,<br/>ggf. PAD/VBA) → sap_exports/<br/>Schnittstelle: Mensch ↔ SAP GUI (wo kein SQL/REST)"])
        H4 --> E2["Re-Run: sap_exports landet im Katalog"]
        E2 --> M["Matcher → matches.json<br/>GapAnalysis → gaps.json<br/>GapSearch (Jira/Outlook/…) → gap_evidence.json<br/>Coverage → coverage.json"]
    end

    subgraph P3["3 Klärung & Antrag"]
        M --> H5(["🧑 HITL 5: Gaps/Coverage sichten<br/>profile_overrides setzen, Prioritäten<br/>Schnittstelle: Tool ↔ Fachbereich (interne Klärung)"])
        H5 --> C["Clarification-Agent: Mail-Entwürfe<br/>extern (contact.email der Stelle) + intern (Wissensträger)"]
        C --> H6(["🧑 HITL 6: Mails prüfen & senden<br/>z. B. Gmail-Draft freigeben<br/>Schnittstelle: Tool ↔ E-Mail-System ↔ Behörde/Fachabteilung"])
        H6 --> W["Writer: Antrags-Entwürfe out/applications/*.md"]
        W --> H7(["🧑 HITL 7: Antrag reviewen & einreichen<br/>beim Antragsportal der Behörde<br/>Schnittstelle: Tool ↔ Antragsportal (Rechtsakt)"])
        H7 --> B["Bewilligungsprozess der Behörde"]
        B --> H8(["🧑 HITL 8: Rückfragen/Nachweise beantworten<br/>(loopt zurück zu H5/H6)<br/>Schnittstelle: Behörde ↔ Unternehmen"])
    end

    H8 --> H9(["🧑 HITL 9: Regeln & Runbook pflegen<br/>neue Bekanntmachungen, Programmänderungen,<br/>sap-guide-Rezepte ergänzen<br/>Schnittstelle: Förderrecht-Änderungen ↔ programs/ + runbook.yaml"])
    H9 --> R
```

## Tabelle: HITL-Aufgabe → Schnittstellenfunktion

| # | HITL-Aufgabe | Prozess-Schritt | Schnittstellenfunktion | Artefakt | Risiko wenn übersprungen |
|---|---|---|---|---|---|
| 1 | Env-Keys/Tokens setzen (`FOERDERPILOT_LLM_API_KEY`, `FOERDERPILOT_WEB_TOKEN`, `env:`-DB-URL, REST-Tokens) | Setup | Tool ↔ LLM / Web-UI / DB / M365 / Jira (**Authentifizierung**) | `config.yaml` + Env | Tool läuft nicht / 401 / keine Daten |
| 2 | Zugriffe beantragen (DBA-Ticket read-only SQL; Jira-PAT; Graph-App-Consent) | Setup | Tool ↔ ERP (HANA) / Jira / Outlook / Power BI (**Autorisierung**) | GRANT durch DBA, Tokens | Kein Lesezugriff auf proprietäre Systeme |
| 3 | Research-Drafts reviewen, `manual`-Liste abarbeiten, nach `programs/` freigeben | Research | Förderquellen (Web/PDF/Portale) ↔ **Regelwerk** (Korrektheit der Kriterien) | `programs/research/*` → `programs/` | Falsche/ungültige Förderregeln matchen falsch |
| 4 | SAP-GUI-Navigation & Export bei Lücken (`sap-guide`, ggf. PAD/VBA), Intake nach `sap_exports/` | Datenerfassung | **Mensch ↔ SAP GUI** (wo kein SQL/REST möglich) | `sap_exports/*` | Fehlende Profil-Felder → Programm nicht eligible |
| 5 | Gaps/Coverage sichten, `profile_overrides` setzen, Priorisieren | Vor Match | Tool ↔ **Fachbereich** (interne Klärung) | `coverage.json`, Config | Lücken bleiben offen |
| 6 | Klärungs-Mails prüfen & senden (extern: Behörde `contact.email`; intern: Wissensträger) | Klärung | Tool ↔ **E-Mail-System** ↔ Behörde / Abteilung | `out/emails/*.md` (Entwurf → Send) | Unklare Formalismen → Ablehnung/Rückfragen |
| 7 | Antrag reviewen & im Antragsportal einreichen | Antrag | Tool ↔ **Antragsportal der Behörde** (Rechtsakt) | `out/applications/*.md` → Portal | Antrag ungültig/nicht fristgerecht |
| 8 | Rückfragen/Nachweise der Behörde beantworten (Loop) | Bewilligung | **Behörde ↔ Unternehmen** | Nachweise | Verzögerung/Ablehnung |
| 9 | Regeln & Runbook pflegen (Programmänderungen, neue Bekanntmachungen, FI/SD/MM-Rezepte) | Betrieb | Förderrecht-Änderungen ↔ `programs/` + `runbook.yaml` | Updates | Veraltete Kriterien |

## Grundsatz

Der Agent liest, recherchiert, matcht, formuliert – **rechtsverbindlich handeln, berechtigen und
genehmigen muss der Mensch**. Jeder HITL-Punkt hat ein entsprechendes Artefakt (`programs/`, `out/*.json`,
Mail-Entwürfe, Antrag), sodass jeder Eingriff auditierbar ist (`out/trace.json`).
