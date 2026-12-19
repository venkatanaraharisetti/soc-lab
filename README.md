# SOC Home Lab

A home Security Operations Center lab: detection tooling running in Ubuntu (WSL2) watching a Windows 11 host, plus the incident tickets and log evidence produced while working in it. Everything in this repository belongs to this one lab.

## Stack

| Tool | Version | Where | Role |
|---|---|---|---|
| Wazuh (manager, indexer, dashboard) | 4.14.11 | WSL2 Ubuntu (`soc-lab`) | SIEM / alerting, `https://localhost` |
| Wazuh agent + Sysmon | 4.14.11 | Windows host | Endpoint telemetry |
| Suricata | 8.0.3 | WSL2 | Network IDS (`eve.json`) |
| Zeek | 9.0.2 | WSL2 | Network metadata (conn / dns / ssl logs) |
| Velociraptor | 0.77.5 | WSL2 server, Windows client | DFIR / endpoint hunting, `:8889` |
| Elasticsearch + Kibana | 9.6.0 | WSL2 | Extra analytics, `:9201` / `:5601` |
| Sigma + pySigma | r2026-07-01 | Windows | Vendor-neutral detection rules |

Full operating instructions: [SOC-LAB-GUIDE.md](SOC-LAB-GUIDE.md).

## Layout

```
soc-lab/
├── New Ticket.bat          double-click: open a new incident ticket (kept only if you save it)
├── Export Logs.bat         double-click: snapshot recent lab logs into logs\<date_time>\
├── SOC-LAB-GUIDE.md        how the lab works, the `soc` helper, rules, practice loop
├── ticketing/
│   ├── SOC_Incident_Ticket_Template.pdf   blank fillable ticket form (read-only)
│   ├── SOC_Incident_Ticket_Template.md    the same fields as Markdown + JSON (for SOAR/API)
│   ├── New-SocTicket.ps1                  creates Tickets\SOC-YYYY-NNNNN.pdf from the template
│   ├── build_soc_ticket_pdf.py            regenerates the template (pip install reportlab)
│   └── Tickets/                           filled-in incident tickets
├── logs/<date_time>Z/      exported evidence: wazuh/alerts.json, suricata/, zeek/, SUMMARY.txt (SHA256s)
├── rules/                  custom rules as loaded in the lab (Wazuh local_rules.xml, Suricata local.rules)
├── wsl/                    Ubuntu install / config scripts and the `soc` helper
└── windows/                Windows agent + Sysmon install script, log export script
```

## Workflow: alert to ticket to GitHub

1. Investigate an alert in the Wazuh dashboard (or `soc alerts` in Ubuntu).
2. Double-click **Export Logs.bat**. Note the folder it prints, e.g. `logs\2026-12-19_211056Z`.
3. Double-click **New Ticket.bat**, fill in the ticket, and put that logs folder and the hashes from its `SUMMARY.txt` into section 11 (Evidence). Press Save.
4. Publish:
   ```powershell
   git add -A
   git commit -m "SOC-2026-00002: <short title>"
   git push
   ```

## Not in this repository

- Lab passwords (`CREDENTIALS-lab.txt`) are never committed.
- Installers and third-party binaries (Wazuh agent MSI, Velociraptor MSI, Sysinternals Sysmon, `sysmonconfig.xml`) must be downloaded from their vendors.
- The Sigma rule repository and the Python venv must be re-created locally.

All data comes from a personal lab. IP addresses are private (RFC 1918 / WSL) addresses.
