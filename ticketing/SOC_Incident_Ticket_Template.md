# SOC Security Incident Ticket — Template

> Copy this template for each new ticket. Fill in every field; write `N/A` when a field does not apply, rather than deleting it.
> Record all timestamps in **UTC, ISO 8601** (e.g. `2026-12-19T14:32:05Z`).
> **TLP** (Traffic Light Protocol) label for this ticket: `TLP:RED` / `TLP:AMBER` / `TLP:GREEN` / `TLP:CLEAR`

---

## 1. Ticket Header

| Field | Value |
|---|---|
| **Ticket ID** | `SOC-YYYY-NNNNN` |
| **Title / Summary** | _One line: what, where, and who, e.g. "Suspicious PowerShell execution on WS-FIN-042"_ |
| **Ticket Type** | Alert / Event / Incident / Service Request / Vulnerability / Threat Intel |
| **Status** | New / Triage / In Progress / Pending (Customer/3rd Party) / Contained / Eradicated / Recovered / Closed / False Positive |
| **Severity** | Critical (P1) / High (P2) / Medium (P3) / Low (P4) / Informational (P5) |
| **Priority** | P1 / P2 / P3 / P4 |
| **Confidence** | High / Medium / Low |
| **Incident Category** | _See §14 for the list_ |
| **TLP** | RED / AMBER / GREEN / CLEAR |
| **Reported By** | _Name / system (e.g. Wazuh rule 100200, user report, EDR)_ |
| **Detection Source** | SIEM / EDR / IDS-IPS / Firewall / Email Gateway / DLP / User Report / Threat Intel / Third Party |
| **Assigned Analyst** | _Name (L1 / L2 / L3)_ |
| **Assigned Team / Queue** | _e.g. SOC-L1, IR Team, Threat Hunting_ |
| **Escalated To** | _Name / team, if any_ |
| **Related Tickets** | _Linked ticket IDs (parent/child/duplicate)_ |
| **Customer / Business Unit** | _Affected organization or department_ |

---

## 2. Timeline (Key Timestamps — UTC)

| Milestone | Timestamp (UTC) | Notes |
|---|---|---|
| Event first occurred (earliest known activity) | | |
| Alert generated / detected | | |
| Ticket created | | |
| Analyst acknowledged | | |
| Triage completed | | |
| Escalated | | |
| Containment started | | |
| Containment completed | | |
| Eradication completed | | |
| Recovery completed | | |
| Ticket closed | | |

**Calculated metrics**

| Metric | Value |
|---|---|
| MTTD — Mean Time to Detect (occurred → detected) | |
| MTTA — Time to Acknowledge (detected → acknowledged) | |
| MTTC — Time to Contain (detected → contained) | |
| MTTR — Time to Resolve (detected → closed) | |
| SLA Target / SLA Met? | _e.g. P1 = 15 min response / Yes / No_ |

---

## 3. Alert / Detection Details

| Field | Value |
|---|---|
| **Alert Name** | |
| **Alert ID / Event ID** | |
| **Rule / Signature ID** | _e.g. Wazuh rule ID, Suricata SID, Sigma rule name_ |
| **Rule Description** | |
| **Detection Platform** | _e.g. Wazuh, Splunk, Elastic, Sentinel, CrowdStrike, Suricata, Zeek_ |
| **Log Source** | _e.g. Windows Security, Sysmon, firewall, proxy, DNS, O365_ |
| **Event Count** | |
| **First Seen** | |
| **Last Seen** | |
| **MITRE ATT&CK Tactic(s)** | _e.g. TA0002 Execution_ |
| **MITRE ATT&CK Technique(s)** | _e.g. T1059.001 PowerShell_ |
| **Kill Chain Phase** | Recon / Weaponization / Delivery / Exploitation / Installation / C2 / Actions on Objectives |

---

## 4. Affected Assets

| # | Hostname | IP Address | MAC | OS / Version | Asset Owner | Asset Criticality | Location / Zone | Role |
|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | Critical / High / Med / Low | _e.g. DMZ, Corp LAN, Cloud_ | Victim / Source / Pivot |
| 2 | | | | | | | | |

### Affected Users / Accounts

| # | Username | Display Name | Department | Account Type | Privileged? | Action Taken |
|---|---|---|---|---|---|---|
| 1 | | | | User / Service / Admin / Shared | Yes / No | _e.g. password reset, disabled_ |

---

## 5. Network Details

| Field | Value |
|---|---|
| **Source IP** | |
| **Source Port** | |
| **Source Hostname / Geo** | |
| **Destination IP** | |
| **Destination Port** | |
| **Destination Hostname / Geo** | |
| **Protocol** | TCP / UDP / ICMP / HTTP(S) / DNS / SMB / RDP / SSH / other |
| **Direction** | Inbound / Outbound / Lateral (East-West) |
| **Bytes In / Out** | |
| **URL / Domain** | _Defang: hxxps://evil[.]com/path_ |
| **User Agent** | |
| **Firewall / Proxy Action** | Allowed / Blocked / Dropped |

---

## 6. Indicators of Compromise (IOCs)

> Defang all IOCs: `hxxp://`, `example[.]com`, `192.168.1[.]10`.

| # | IOC Type | Value | Context / Where Seen | Reputation / TI Result | First Seen | Action (Blocked / Monitored) |
|---|---|---|---|---|---|---|
| 1 | IP | | | _e.g. VirusTotal 12/90, AbuseIPDB 95%_ | | |
| 2 | Domain | | | | | |
| 3 | URL | | | | | |
| 4 | File Hash (SHA256) | | | | | |
| 5 | File Hash (MD5/SHA1) | | | | | |
| 6 | File Name / Path | | | | | |
| 7 | Email Sender / Subject | | | | | |
| 8 | Registry Key | | | | | |
| 9 | Process / Command Line | | | | | |
| 10 | Mutex / Service / Scheduled Task | | | | | |

---

## 7. Raw Log / Event Evidence

> Paste the relevant raw log lines (redact secrets/PII as policy requires). Note the query used to retrieve them so others can reproduce it.

**Query used**

```
<SIEM query, e.g. KQL / SPL / Lucene / Wazuh filter>
```

**Raw log(s)**

```
<timestamp> <host> <source> <raw event text / JSON>
```

**Process tree / command line (if endpoint)**

```
parent.exe (PID xxxx)
 └── child.exe (PID xxxx)  "command line arguments"
```

---

## 8. Investigation & Analysis

### 8.1 Description of the Event
_What happened, in plain language. Who, what, when, where, how._

### 8.2 Triage Checklist

- [ ] Alert validated against raw logs (not just the alert summary)
- [ ] Asset and user context checked (CMDB / AD / HR)
- [ ] IOCs enriched with threat intelligence (VirusTotal, AbuseIPDB, OTX, MISP, etc.)
- [ ] Searched for same IOCs across the environment (scope)
- [ ] Checked for related alerts on same host/user (±24 h)
- [ ] Checked for known/approved activity (change tickets, pentest, admin tasks)
- [ ] Determined true positive / false positive / benign true positive
- [ ] MITRE ATT&CK mapping recorded

### 8.3 Analyst Findings
_Step-by-step findings, with evidence references._

### 8.4 Root Cause
_e.g. phishing email with malicious macro, unpatched CVE-XXXX-XXXX, weak credentials, misconfiguration._

### 8.5 Scope / Blast Radius
_How many hosts, users, and data sets are affected? Is it spreading?_

### 8.6 Verdict

| Field | Value |
|---|---|
| **Classification** | True Positive / False Positive / Benign True Positive / Inconclusive |
| **Malicious Intent?** | Yes / No / Unknown |
| **Attack Successful?** | Yes / No / Partially / Unknown |
| **Threat Actor / Campaign (if known)** | |

---

## 9. Business Impact Assessment

| Field | Value |
|---|---|
| **Confidentiality Impact** | None / Low / Medium / High |
| **Integrity Impact** | None / Low / Medium / High |
| **Availability Impact** | None / Low / Medium / High |
| **Data Involved** | PII / PHI / PCI / Credentials / IP / Financial / None |
| **Records Affected (approx.)** | |
| **Data Exfiltration Confirmed?** | Yes / No / Suspected |
| **Services Disrupted** | |
| **Downtime Duration** | |
| **Estimated Financial Impact** | |
| **Regulatory / Notification Required?** | Yes / No — _GDPR (72 h), HIPAA, PCI-DSS, DPDP Act, CERT-In (6 h), SEC, etc._ |

---

## 10. Response Actions (NIST SP 800-61 Phases)

### 10.1 Containment

| # | Action | Performed By | Timestamp (UTC) | Result |
|---|---|---|---|---|
| 1 | _e.g. Isolated host WS-FIN-042 via EDR_ | | | |
| 2 | _e.g. Blocked IP 203.0.113[.]5 on perimeter firewall_ | | | |
| 3 | _e.g. Disabled user account jdoe_ | | | |

### 10.2 Eradication

| # | Action | Performed By | Timestamp (UTC) | Result |
|---|---|---|---|---|
| 1 | _e.g. Removed malicious scheduled task / persistence_ | | | |
| 2 | _e.g. Reimaged host_ | | | |

### 10.3 Recovery

| # | Action | Performed By | Timestamp (UTC) | Result |
|---|---|---|---|---|
| 1 | _e.g. Restored from clean backup_ | | | |
| 2 | _e.g. Re-enabled account after password reset + MFA re-enrolment_ | | | |
| 3 | _e.g. Enhanced monitoring on host for 14 days_ | | | |

---

## 11. Evidence & Chain of Custody

| # | Evidence Item | Type | Collected From | Collected By | Timestamp (UTC) | Hash (SHA256) | Storage Location |
|---|---|---|---|---|---|---|---|
| 1 | | Memory dump / Disk image / PCAP / Log export / Screenshot / Email (.eml) / Malware sample | | | | | |

**Chain of custody transfers**

| Evidence # | Released By | Received By | Timestamp (UTC) | Purpose |
|---|---|---|---|---|
| | | | | |

---

## 12. Communication & Escalation Log

| Timestamp (UTC) | From | To | Channel | Summary |
|---|---|---|---|---|
| | | _e.g. SOC Manager, CISO, IT Ops, Legal, Asset Owner_ | Email / Phone / Chat / Bridge call | |

**Escalation matrix (reference)**

| Severity | Notify | Within |
|---|---|---|
| P1 Critical | SOC Manager, IR Lead, CISO | 15 min |
| P2 High | SOC Manager, IR Lead | 30 min |
| P3 Medium | Shift Lead | 4 h |
| P4 Low | Queue only | 24 h |

---

## 13. Work Log / Analyst Notes (chronological)

| Timestamp (UTC) | Analyst | Note |
|---|---|---|
| | | _Ticket opened from alert X. Starting triage._ |
| | | |

---

## 14. Reference — Incident Categories

| Code | Category | Examples |
|---|---|---|
| CAT-1 | Malware | Ransomware, trojan, worm, cryptominer |
| CAT-2 | Phishing / Social Engineering | Credential phishing, BEC, vishing |
| CAT-3 | Unauthorized Access | Brute force, credential stuffing, privilege escalation |
| CAT-4 | Data Exfiltration / Leakage | DLP hit, abnormal upload, cloud storage leak |
| CAT-5 | Denial of Service | DDoS, resource exhaustion |
| CAT-6 | Web Application Attack | SQLi, XSS, RCE, path traversal |
| CAT-7 | Insider Threat | Policy violation, data theft by employee |
| CAT-8 | Reconnaissance / Scanning | Port scans, vulnerability scans |
| CAT-9 | Vulnerability Exploitation | Exploit of known CVE |
| CAT-10 | Policy Violation | Unapproved software, shadow IT |
| CAT-11 | Lost / Stolen Device | Laptop, phone, removable media |
| CAT-12 | Cloud / Identity Misconfiguration | Public bucket, excessive IAM permissions |

### Severity Matrix (Impact × Urgency)

| Impact ↓ / Urgency → | High | Medium | Low |
|---|---|---|---|
| **High** (critical asset, data loss, spreading) | P1 Critical | P2 High | P3 Medium |
| **Medium** (single important asset/user) | P2 High | P3 Medium | P4 Low |
| **Low** (no business impact) | P3 Medium | P4 Low | P5 Info |

---

## 15. Closure

| Field | Value |
|---|---|
| **Resolution Summary** | |
| **Resolution Code** | Resolved – Remediated / False Positive – Tuned / Benign – Expected Activity / Duplicate / Risk Accepted / Transferred |
| **Detection Tuning Required?** | Yes / No — _rule ID and change requested_ |
| **Lessons Learned** | |
| **Recommendations / Preventive Actions** | _e.g. patch CVE, enforce MFA, block macros, user awareness training_ |
| **Follow-up Tickets Created** | |
| **Post-Incident Review Held?** | Yes / No — _date_ |
| **Closed By** | |
| **Reviewed / Approved By** | _SOC Lead / Manager_ |
| **Closure Timestamp (UTC)** | |

---

## Appendix A — Same ticket as JSON (for SOAR / API ingestion)

```json
{
  "ticket_id": "SOC-YYYY-NNNNN",
  "title": "",
  "type": "Incident",
  "status": "New",
  "severity": "High",
  "priority": "P2",
  "confidence": "Medium",
  "category": "CAT-1 Malware",
  "tlp": "AMBER",
  "reported_by": "",
  "detection_source": "SIEM",
  "assigned_analyst": "",
  "assigned_team": "SOC-L1",
  "related_tickets": [],
  "timestamps": {
    "event_first_seen": "2026-12-19T00:00:00Z",
    "detected": "",
    "created": "",
    "acknowledged": "",
    "contained": "",
    "resolved": "",
    "closed": ""
  },
  "alert": {
    "name": "",
    "alert_id": "",
    "rule_id": "",
    "platform": "",
    "log_source": "",
    "event_count": 0,
    "mitre_attack": [{ "tactic": "TA0002", "technique": "T1059.001" }]
  },
  "assets": [
    { "hostname": "", "ip": "", "os": "", "owner": "", "criticality": "High" }
  ],
  "users": [
    { "username": "", "privileged": false, "action_taken": "" }
  ],
  "network": {
    "src_ip": "", "src_port": null,
    "dst_ip": "", "dst_port": null,
    "protocol": "", "direction": "Outbound",
    "url": "", "action": "Allowed"
  },
  "iocs": [
    { "type": "sha256", "value": "", "context": "", "reputation": "", "action": "Blocked" }
  ],
  "raw_logs": [""],
  "analysis": {
    "description": "",
    "findings": "",
    "root_cause": "",
    "scope": "",
    "verdict": "True Positive",
    "attack_successful": "Unknown"
  },
  "impact": {
    "confidentiality": "Low",
    "integrity": "Low",
    "availability": "None",
    "data_types": [],
    "exfiltration": "No",
    "regulatory_notification_required": false
  },
  "response": {
    "containment": [{ "action": "", "by": "", "time": "", "result": "" }],
    "eradication": [],
    "recovery": []
  },
  "evidence": [
    { "item": "", "type": "", "collected_by": "", "time": "", "sha256": "", "location": "" }
  ],
  "work_log": [
    { "time": "", "analyst": "", "note": "" }
  ],
  "closure": {
    "resolution_summary": "",
    "resolution_code": "",
    "tuning_required": false,
    "lessons_learned": "",
    "recommendations": "",
    "closed_by": "",
    "approved_by": ""
  }
}
```
