"""Builds a fillable (AcroForm) PDF ticket for SOC security incidents.

Run:  python build_soc_ticket_pdf.py [output.pdf]
Needs: pip install reportlab
"""
import re
import sys

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

W, H = A4
M = 36                 # page margin
CW = W - 2 * M         # content width
BOTTOM = 48            # lowest y content may reach

NAVY = colors.HexColor("#1F3A5F")
LIGHT = colors.HexColor("#E3EAF3")
FIELD = colors.HexColor("#F6F8FB")
BORDER = colors.HexColor("#8C9DB3")
GREY = colors.HexColor("#4A4A4A")

TS_TIP = "UTC, ISO 8601: YYYY-MM-DDThh:mm:ssZ"


def slug(text):
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_").lower()[:24] or "col"


class Form:
    def __init__(self, path):
        self.c = canvas.Canvas(path, pagesize=A4)
        self.c.setTitle("SOC Security Incident Ticket")
        self.c.setSubject("Security incident / alert ticket template for SOC")
        self.c.setAuthor("Security Operations Center")
        self.page = 0
        self.names = set()
        self.new_page()

    # ---------- page furniture ----------
    def new_page(self):
        if self.page:
            self.footer()
            self.c.showPage()
        self.page += 1
        c = self.c
        c.setFillColor(NAVY)
        c.rect(0, H - 28, W, 28, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(M, H - 18, "SOC SECURITY INCIDENT TICKET")
        c.setFont("Helvetica", 8)
        c.drawRightString(W - M, H - 18, "CONFIDENTIAL - handle according to the TLP label")
        self.y = H - 28 - 12

    def footer(self):
        c = self.c
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.5)
        c.line(M, 34, W - M, 34)
        c.setFont("Helvetica", 7)
        c.setFillColor(GREY)
        c.drawString(M, 24, "Timestamps: UTC, ISO 8601 (YYYY-MM-DDThh:mm:ssZ).  "
                            "Defang IOCs: hxxp://, example[.]com, 10.0.0[.]1")
        c.drawRightString(W - M, 24, f"Page {self.page}")

    def finish(self):
        self.footer()
        self.c.save()

    def ensure(self, h):
        if self.y - h < BOTTOM:
            self.new_page()

    def uname(self, name):
        assert name not in self.names, f"duplicate field {name}"
        self.names.add(name)
        return name

    # ---------- primitives ----------
    def textfield(self, name, x, y, w, h, tip="", multiline=False, fs=8, mono=False):
        self.c.acroForm.textfield(
            name=self.uname(name), tooltip=tip or name.replace("_", " "),
            x=x, y=y, width=w, height=h,
            borderStyle="solid", borderWidth=0.5, borderColor=BORDER,
            fillColor=FIELD, textColor=colors.black,
            fontName="Courier" if mono else "Helvetica", fontSize=fs,
            fieldFlags="multiline" if multiline else "", forceBorder=True)

    def choicefield(self, name, x, y, w, h, options, tip="", fs=8):
        self.c.acroForm.choice(
            name=self.uname(name), tooltip=tip or "Pick from the list or type a value",
            value=" ", options=[" "] + list(options),
            x=x, y=y, width=w, height=h,
            borderStyle="solid", borderWidth=0.5, borderColor=BORDER,
            fillColor=FIELD, textColor=colors.black,
            fontName="Helvetica", fontSize=fs, fieldFlags="combo edit", forceBorder=True)

    def checkbox(self, name, x, y, size=9, tip=""):
        self.c.acroForm.checkbox(
            name=self.uname(name), tooltip=tip or name, x=x, y=y, size=size,
            buttonStyle="check", borderColor=BORDER, fillColor=FIELD,
            textColor=colors.black, borderWidth=0.5, forceBorder=True, checked=False)

    def label(self, text, x, y, size=7, bold=True, color=GREY):
        self.c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        self.c.setFillColor(color)
        self.c.drawString(x, y, text)

    # ---------- blocks ----------
    def section(self, title):
        self.ensure(70)
        self.y -= 8
        c = self.c
        c.setFillColor(NAVY)
        c.rect(M, self.y - 16, CW, 16, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(M + 6, self.y - 11.5, title.upper())
        self.y -= 24

    def sub(self, title):
        self.ensure(40)
        self.y -= 2
        self.label(title, M, self.y - 8, size=8.5, color=NAVY)
        self.y -= 14

    def note(self, text, size=7.5):
        lines = simpleSplit(text, "Helvetica-Oblique", size, CW)
        self.ensure(len(lines) * (size + 2) + 2)
        self.c.setFont("Helvetica-Oblique", size)
        self.c.setFillColor(GREY)
        for ln in lines:
            self.c.drawString(M, self.y - size, ln)
            self.y -= size + 2
        self.y -= 3

    def grid(self, items, cols=2):
        """items: dicts with l (label), n (name), opts (dropdown list), tip, span."""
        gap = 8
        colw = (CW - gap * (cols - 1)) / cols
        rowh = 29
        col = 0
        for it in items:
            span = it.get("span", 1)
            if col + span > cols:
                col = 0
                self.y -= rowh
            if col == 0:
                self.ensure(rowh)
            x = M + col * (colw + gap)
            w = colw * span + gap * (span - 1)
            self.label(it["l"], x, self.y - 8)
            fy, fh = self.y - 26, 15
            if it.get("opts"):
                self.choicefield(it["n"], x, fy, w, fh, it["opts"], it.get("tip", ""))
            else:
                self.textfield(it["n"], x, fy, w, fh, it.get("tip", ""))
            col += span
        self.y -= rowh

    def textarea(self, label, name, h, tip="", mono=False):
        self.ensure(h + 14)
        self.label(label, M, self.y - 8)
        self.textfield(name, M, self.y - 12 - h, CW, h, tip, multiline=True,
                       fs=7.5 if mono else 8, mono=mono)
        self.y -= h + 16

    def table(self, prefix, headers, ratios, nrows=0, fixed=None, choices=None,
              tips=None, rowh=17):
        """Editable table. headers[0] == '#' gives a numbered column.
        fixed: list of printed labels for the first column (one row each)."""
        choices = choices or {}
        tips = tips or {}
        total = sum(ratios)
        widths = [CW * r / total for r in ratios]
        rows = fixed if fixed else list(range(1, nrows + 1))
        head_lines = [simpleSplit(h, "Helvetica-Bold", 7, w - 4) for h, w in zip(headers, widths)]
        head_h = max(len(l) for l in head_lines) * 8 + 6
        keys = [slug(h) for h in headers]

        def draw_head():
            c = self.c
            x = M
            c.setFillColor(LIGHT)
            c.setStrokeColor(BORDER)
            c.setLineWidth(0.5)
            c.rect(M, self.y - head_h, CW, head_h, fill=1, stroke=1)
            c.setFillColor(NAVY)
            c.setFont("Helvetica-Bold", 7)
            for lines, w in zip(head_lines, widths):
                ty = self.y - 9
                for ln in lines:
                    c.drawString(x + 3, ty, ln)
                    ty -= 8
                x += w
            self.y -= head_h

        self.ensure(head_h + rowh * min(len(rows), 3))
        draw_head()
        for r, row in enumerate(rows, start=1):
            if self.y - rowh < BOTTOM:
                self.new_page()
                draw_head()
            x = M
            for ci, (key, w) in enumerate(zip(keys, widths)):
                fy = self.y - rowh
                if ci == 0 and (fixed or headers[0] == "#"):
                    self.c.setStrokeColor(BORDER)
                    self.c.setLineWidth(0.5)
                    self.c.rect(x, fy, w, rowh, fill=0, stroke=1)
                    text = str(row)
                    lines = simpleSplit(text, "Helvetica", 7, w - 5)
                    self.c.setFont("Helvetica", 7)
                    self.c.setFillColor(colors.black)
                    ty = fy + rowh / 2 + (len(lines) - 1) * 3.5 - 2.5
                    for ln in lines:
                        self.c.drawString(x + 3, ty, ln)
                        ty -= 7
                else:
                    name = f"{prefix}_r{r}_{key}"
                    tip = tips.get(ci, headers[ci])
                    if ci in choices:
                        self.choicefield(name, x, fy, w, rowh, choices[ci], tip, fs=7)
                    else:
                        self.textfield(name, x, fy, w, rowh, tip, fs=7)
                x += w
            self.y -= rowh
        self.y -= 8

    def checklist(self, prefix, items):
        for i, text in enumerate(items, start=1):
            self.ensure(14)
            self.checkbox(f"{prefix}_{i}", M + 2, self.y - 11, tip=text)
            self.label(text, M + 16, self.y - 9, size=8, bold=False, color=colors.black)
            self.y -= 14
        self.y -= 4

    def static_table(self, headers, rows, ratios):
        total = sum(ratios)
        widths = [CW * r / total for r in ratios]
        c = self.c

        def draw_row(cells, head=False):
            font = "Helvetica-Bold" if head else "Helvetica"
            split = [simpleSplit(t, font, 7, w - 6) for t, w in zip(cells, widths)]
            h = max(len(s) for s in split) * 8.5 + 5
            self.ensure(h)
            x = M
            for lines, w in zip(split, widths):
                c.setStrokeColor(BORDER)
                c.setLineWidth(0.5)
                c.setFillColor(LIGHT if head else colors.white)
                c.rect(x, self.y - h, w, h, fill=1, stroke=1)
                c.setFillColor(NAVY if head else colors.black)
                c.setFont(font, 7)
                ty = self.y - 9
                for ln in lines:
                    c.drawString(x + 3, ty, ln)
                    ty -= 8.5
                x += w
            self.y -= h

        draw_row(headers, head=True)
        for r in rows:
            draw_row(r)
        self.y -= 8


# ---------------- option lists ----------------
TICKET_TYPE = ["Alert", "Event", "Incident", "Service Request", "Vulnerability", "Threat Intel"]
STATUS = ["New", "Triage", "In Progress", "Pending - Customer/3rd Party", "Contained",
          "Eradicated", "Recovered", "Closed", "False Positive"]
SEVERITY = ["P1 - Critical", "P2 - High", "P3 - Medium", "P4 - Low", "P5 - Informational"]
PRIORITY = ["P1", "P2", "P3", "P4", "P5"]
CONF = ["High", "Medium", "Low"]
TLP = ["TLP:RED", "TLP:AMBER+STRICT", "TLP:AMBER", "TLP:GREEN", "TLP:CLEAR"]
CATEGORY = ["CAT-1 Malware", "CAT-2 Phishing / Social Engineering", "CAT-3 Unauthorized Access",
            "CAT-4 Data Exfiltration / Leakage", "CAT-5 Denial of Service",
            "CAT-6 Web Application Attack", "CAT-7 Insider Threat",
            "CAT-8 Reconnaissance / Scanning", "CAT-9 Vulnerability Exploitation",
            "CAT-10 Policy Violation", "CAT-11 Lost / Stolen Device",
            "CAT-12 Cloud / Identity Misconfiguration"]
SOURCE = ["SIEM", "EDR / XDR", "IDS / IPS", "Firewall", "Email Gateway", "DLP", "Proxy / WAF",
          "User Report", "Threat Intel", "Threat Hunt", "Third Party / Vendor"]
TIER = ["L1", "L2", "L3", "IR Team", "Threat Hunting", "SOC Manager"]
KILL_CHAIN = ["Reconnaissance", "Weaponization", "Delivery", "Exploitation", "Installation",
              "Command & Control", "Actions on Objectives"]
CRIT = ["Critical", "High", "Medium", "Low"]
DIRECTION = ["Inbound", "Outbound", "Lateral (East-West)", "Internal"]
PROTO = ["TCP", "UDP", "ICMP", "HTTP", "HTTPS", "DNS", "SMB", "RDP", "SSH", "SMTP", "FTP", "Other"]
FW_ACTION = ["Allowed", "Blocked", "Dropped", "Reset", "Unknown"]
IOC_TYPE = ["IPv4/IPv6", "Domain", "URL", "SHA256", "SHA1", "MD5", "File name/path", "Email sender",
            "Email subject", "Registry key", "Process / cmdline", "Mutex", "Service / Task", "JA3/JA4", "User agent"]
IOC_ACTION = ["Blocked", "Monitored", "Sinkholed", "Quarantined", "None"]
CLASSIFICATION = ["True Positive", "False Positive", "Benign True Positive", "Inconclusive"]
YNU = ["Yes", "No", "Unknown"]
YNS = ["Yes", "No", "Suspected"]
YN = ["Yes", "No"]
CIA = ["None", "Low", "Medium", "High"]
DATA = ["None", "PII", "PHI", "PCI / Cardholder", "Credentials", "Intellectual Property",
        "Financial", "Multiple"]
ACCT = ["User", "Service", "Admin", "Shared", "Guest", "Cloud / SaaS"]
ROLE = ["Victim", "Source", "Pivot", "Target", "Witness"]
EVIDENCE = ["Memory dump", "Disk image", "PCAP", "Log export", "Screenshot", "Email (.eml)",
            "Malware sample", "EDR triage package", "Other"]
CHANNEL = ["Email", "Phone", "Chat", "Bridge call", "In person", "Ticket comment"]
RESOLUTION = ["Resolved - Remediated", "False Positive - Tuned", "Benign - Expected Activity",
              "Duplicate", "Risk Accepted", "Transferred"]


def build(path):
    f = Form(path)
    f.note("Fill in electronically in Adobe Acrobat Reader, Microsoft Edge, Chrome or Foxit, then "
           "Save As a new file per ticket (e.g. SOC-2026-00042.pdf); or print and fill by hand. "
           "Dropdown fields also accept typed values. Write N/A rather than leaving a field blank.")

    # 1. Header
    f.section("1. Ticket header")
    f.grid([
        dict(l="Ticket ID", n="ticket_id", tip="e.g. SOC-2026-00042"),
        dict(l="Ticket type", n="ticket_type", opts=TICKET_TYPE),
        dict(l="Status", n="status", opts=STATUS),
        dict(l="Title / summary", n="title", span=3,
             tip="What, where, who - e.g. Suspicious PowerShell execution on WS-FIN-042"),
        dict(l="Severity", n="severity", opts=SEVERITY),
        dict(l="Priority", n="priority", opts=PRIORITY),
        dict(l="Confidence", n="confidence", opts=CONF),
        dict(l="Incident category", n="category", opts=CATEGORY, span=2),
        dict(l="TLP", n="tlp", opts=TLP),
        dict(l="Detection source", n="detection_source", opts=SOURCE),
        dict(l="Reported by (person / system / rule)", n="reported_by", span=2),
        dict(l="Assigned analyst", n="assigned_analyst"),
        dict(l="Analyst tier / queue", n="assigned_team", opts=TIER),
        dict(l="Escalated to", n="escalated_to"),
        dict(l="Customer / business unit", n="business_unit"),
        dict(l="Related tickets (parent / child / duplicate)", n="related_tickets", span=2),
    ], cols=3)

    # 2. Timeline
    f.section("2. Timeline (UTC)")
    f.table("timeline", ["Milestone", "Timestamp (UTC)", "Notes"], [2.2, 1.6, 3],
            fixed=["Event first occurred (earliest activity)", "Alert generated / detected",
                   "Ticket created", "Analyst acknowledged", "Triage completed", "Escalated",
                   "Containment started", "Containment completed", "Eradication completed",
                   "Recovery completed", "Ticket closed"],
            tips={1: TS_TIP})
    f.grid([
        dict(l="Time to detect (occurred > detected)", n="mttd"),
        dict(l="Time to acknowledge (detected > ack)", n="mtta"),
        dict(l="Time to contain (detected > contained)", n="mttc"),
        dict(l="Time to resolve (detected > closed)", n="mttr"),
        dict(l="SLA target", n="sla_target", tip="e.g. P1 = 15 min response"),
        dict(l="SLA met?", n="sla_met", opts=YN),
    ], cols=3)

    # 3. Alert
    f.section("3. Alert / detection details")
    f.grid([
        dict(l="Alert name", n="alert_name", span=2),
        dict(l="Alert ID / event ID", n="alert_id"),
        dict(l="Rule / signature ID", n="rule_id", tip="Wazuh rule ID, Suricata SID, Sigma rule..."),
        dict(l="Detection platform", n="platform",
             opts=["Wazuh", "Splunk", "Elastic", "Microsoft Sentinel", "QRadar", "CrowdStrike",
                   "Defender for Endpoint", "Suricata", "Zeek", "Velociraptor", "Other"]),
        dict(l="Log source", n="log_source", tip="Windows Security, Sysmon, firewall, proxy, DNS, O365..."),
        dict(l="Rule description", n="rule_description", span=3),
        dict(l="Event count", n="event_count"),
        dict(l="First seen (UTC)", n="alert_first_seen", tip=TS_TIP),
        dict(l="Last seen (UTC)", n="alert_last_seen", tip=TS_TIP),
        dict(l="MITRE ATT&CK tactic(s)", n="mitre_tactic", tip="e.g. TA0002 Execution"),
        dict(l="MITRE ATT&CK technique(s)", n="mitre_technique", tip="e.g. T1059.001 PowerShell"),
        dict(l="Kill chain phase", n="kill_chain", opts=KILL_CHAIN),
    ], cols=3)

    # 4. Assets
    f.section("4. Affected assets and accounts")
    f.sub("Hosts / assets")
    f.table("asset", ["#", "Hostname", "IP address", "MAC", "OS / version", "Owner",
                      "Criticality", "Zone / location", "Role"],
            [0.35, 1.5, 1.25, 1.25, 1.2, 1.1, 1, 1.1, 0.9], nrows=4,
            choices={6: CRIT, 8: ROLE})
    f.sub("User / service accounts")
    f.table("user", ["#", "Username", "Display name", "Department", "Account type",
                     "Privileged?", "Action taken"],
            [0.35, 1.4, 1.5, 1.2, 1.1, 0.8, 2], nrows=3,
            choices={4: ACCT, 5: YN}, tips={6: "e.g. password reset, disabled, MFA reset"})

    # 5. Network
    f.section("5. Network details")
    f.grid([
        dict(l="Source IP", n="src_ip"), dict(l="Source port", n="src_port"),
        dict(l="Source hostname / geo", n="src_geo"),
        dict(l="Destination IP", n="dst_ip"), dict(l="Destination port", n="dst_port"),
        dict(l="Destination hostname / geo", n="dst_geo"),
        dict(l="Protocol", n="protocol", opts=PROTO),
        dict(l="Direction", n="direction", opts=DIRECTION),
        dict(l="Firewall / proxy action", n="fw_action", opts=FW_ACTION),
        dict(l="URL / domain (defanged)", n="url", span=2, tip="hxxps://evil[.]com/path"),
        dict(l="Bytes in / out", n="bytes"),
        dict(l="User agent", n="user_agent", span=3),
    ], cols=3)

    # 6. IOCs
    f.section("6. Indicators of compromise (IOCs)")
    f.note("Defang every IOC (hxxp://, example[.]com, 192.168.1[.]10). Record the threat-intel "
           "result, e.g. VirusTotal 12/90, AbuseIPDB 95%, MISP event ID.")
    f.table("ioc", ["#", "IOC type", "Value (defanged)", "Context / where seen",
                    "Reputation / TI result", "First seen (UTC)", "Action"],
            [0.35, 1.2, 2.4, 1.6, 1.4, 1.1, 0.95], nrows=10,
            choices={1: IOC_TYPE, 6: IOC_ACTION}, tips={5: TS_TIP})

    # 7. Raw logs
    f.section("7. Raw log / event evidence")
    f.textarea("SIEM query used (KQL / SPL / Lucene / Wazuh filter) - so others can reproduce",
               "siem_query", 40, mono=True)
    f.textarea("Raw log lines (redact secrets / PII as policy requires)", "raw_logs", 150, mono=True)
    f.textarea("Process tree / command line (endpoint events)", "process_tree", 70, mono=True,
               tip="parent.exe (PID) > child.exe (PID) \"command line\"")

    # 8. Investigation
    f.section("8. Investigation and analysis")
    f.textarea("8.1 Description of the event - who, what, when, where, how", "description", 60)
    f.sub("8.2 Triage checklist")
    f.checklist("triage", [
        "Alert validated against raw logs (not only the alert summary)",
        "Asset and user context checked (CMDB / Active Directory / HR)",
        "IOCs enriched with threat intel (VirusTotal, AbuseIPDB, OTX, MISP...)",
        "Same IOCs searched across the whole environment (scope)",
        "Related alerts on the same host / user checked (+/- 24 h)",
        "Known / approved activity ruled out (change ticket, pentest, admin task)",
        "Verdict decided: true positive / false positive / benign",
        "MITRE ATT&CK mapping recorded",
    ])
    f.textarea("8.3 Analyst findings (step by step, with evidence references)", "findings", 110)
    f.textarea("8.4 Root cause (e.g. phishing macro, unpatched CVE, weak credentials)",
               "root_cause", 40)
    f.textarea("8.5 Scope / blast radius (hosts, users, data affected; is it spreading?)",
               "scope", 40)
    f.sub("8.6 Verdict")
    f.grid([
        dict(l="Classification", n="classification", opts=CLASSIFICATION),
        dict(l="Malicious intent?", n="malicious", opts=YNU),
        dict(l="Attack successful?", n="successful", opts=["Yes", "No", "Partially", "Unknown"]),
        dict(l="Threat actor / campaign (if known)", n="threat_actor", span=3),
    ], cols=3)

    # 9. Impact
    f.section("9. Business impact assessment")
    f.grid([
        dict(l="Confidentiality impact", n="impact_c", opts=CIA),
        dict(l="Integrity impact", n="impact_i", opts=CIA),
        dict(l="Availability impact", n="impact_a", opts=CIA),
        dict(l="Data involved", n="data_type", opts=DATA),
        dict(l="Records affected (approx.)", n="records"),
        dict(l="Data exfiltration confirmed?", n="exfil", opts=YNS),
        dict(l="Services disrupted", n="services", span=2),
        dict(l="Downtime duration", n="downtime"),
        dict(l="Estimated financial impact", n="financial"),
        dict(l="Regulatory notification required?", n="reg_required", opts=YNU),
        dict(l="Regulation / deadline", n="regulation",
             tip="e.g. CERT-In 6 h, GDPR 72 h, DPDP Act, HIPAA, PCI-DSS, SEC"),
    ], cols=3)

    # 10. Response
    f.section("10. Response actions (NIST SP 800-61)")
    for key, title, hint in [
        ("contain", "10.1 Containment", "e.g. isolated host via EDR, blocked IP on firewall, disabled account"),
        ("eradicate", "10.2 Eradication", "e.g. removed persistence, deleted malware, reimaged host"),
        ("recover", "10.3 Recovery", "e.g. restored from backup, re-enabled account with MFA, extra monitoring"),
    ]:
        f.sub(title)
        f.table(key, ["#", "Action", "Performed by", "Timestamp (UTC)", "Result"],
                [0.35, 3.2, 1.2, 1.2, 1.6], nrows=4, tips={1: hint, 3: TS_TIP})

    # 11. Evidence
    f.section("11. Evidence and chain of custody")
    f.table("evidence", ["#", "Evidence item", "Type", "Collected from", "Collected by",
                         "Timestamp (UTC)", "SHA256 hash", "Storage location"],
            [0.35, 1.3, 1.05, 1.05, 0.95, 1.05, 1.6, 1.1], nrows=5,
            choices={2: EVIDENCE}, tips={5: TS_TIP})
    f.sub("Custody transfers")
    f.table("custody", ["Evidence #", "Released by", "Received by", "Timestamp (UTC)", "Purpose"],
            [0.8, 1.4, 1.4, 1.2, 2.4], nrows=4, tips={3: TS_TIP})

    # 12. Communication
    f.section("12. Communication and escalation log")
    f.table("comms", ["#", "Timestamp (UTC)", "From", "To", "Channel", "Summary"],
            [0.35, 1.15, 1.1, 1.4, 0.95, 2.8], nrows=6, choices={4: CHANNEL},
            tips={1: TS_TIP, 3: "e.g. SOC Manager, CISO, IT Ops, Legal, asset owner"})
    f.sub("Escalation matrix (adjust to your SLAs)")
    f.static_table(["Severity", "Notify", "Within"], [
        ["P1 Critical", "SOC Manager, IR Lead, CISO", "15 minutes"],
        ["P2 High", "SOC Manager, IR Lead", "30 minutes"],
        ["P3 Medium", "Shift Lead", "4 hours"],
        ["P4 Low / P5 Info", "Queue only", "24 hours"],
    ], [1, 3, 1])

    # 13. Work log
    f.section("13. Analyst work log (chronological)")
    f.table("worklog", ["Timestamp (UTC)", "Analyst", "Note"], [1.2, 1.1, 5], nrows=14,
            tips={0: TS_TIP})

    # 14. Closure
    f.section("14. Closure")
    f.grid([
        dict(l="Resolution code", n="resolution_code", opts=RESOLUTION),
        dict(l="Detection tuning required?", n="tuning_required", opts=YN),
        dict(l="Rule ID / tuning change requested", n="tuning_change"),
    ], cols=3)
    f.textarea("Resolution summary", "resolution_summary", 50)
    f.textarea("Lessons learned", "lessons_learned", 45)
    f.textarea("Recommendations / preventive actions (patch, MFA, block macros, awareness training)",
               "recommendations", 45)
    f.grid([
        dict(l="Follow-up tickets created", n="followups", span=2),
        dict(l="Post-incident review held? (date)", n="pir"),
        dict(l="Closed by", n="closed_by"),
        dict(l="Reviewed / approved by (SOC Lead / Manager)", n="approved_by"),
        dict(l="Closure timestamp (UTC)", n="closed_at", tip=TS_TIP),
        dict(l="Analyst signature", n="analyst_signature"),
        dict(l="Approver signature", n="approver_signature"),
        dict(l="Signature date", n="signature_date"),
    ], cols=3)

    # 15. Reference
    f.section("15. Reference")
    f.sub("Incident categories")
    f.static_table(["Code", "Category", "Examples"], [
        ["CAT-1", "Malware", "Ransomware, trojan, worm, cryptominer"],
        ["CAT-2", "Phishing / social engineering", "Credential phishing, BEC, vishing"],
        ["CAT-3", "Unauthorized access", "Brute force, credential stuffing, privilege escalation"],
        ["CAT-4", "Data exfiltration / leakage", "DLP hit, abnormal upload, cloud storage leak"],
        ["CAT-5", "Denial of service", "DDoS, resource exhaustion"],
        ["CAT-6", "Web application attack", "SQLi, XSS, RCE, path traversal"],
        ["CAT-7", "Insider threat", "Policy violation, data theft by an employee"],
        ["CAT-8", "Reconnaissance / scanning", "Port scans, vulnerability scans"],
        ["CAT-9", "Vulnerability exploitation", "Exploitation of a known CVE"],
        ["CAT-10", "Policy violation", "Unapproved software, shadow IT"],
        ["CAT-11", "Lost / stolen device", "Laptop, phone, removable media"],
        ["CAT-12", "Cloud / identity misconfiguration", "Public bucket, excessive IAM permissions"],
    ], [0.8, 2.2, 4])
    f.sub("Severity matrix (impact x urgency)")
    f.static_table(["Impact  \\  Urgency", "High", "Medium", "Low"], [
        ["High - critical asset, data loss, spreading", "P1 Critical", "P2 High", "P3 Medium"],
        ["Medium - single important asset / user", "P2 High", "P3 Medium", "P4 Low"],
        ["Low - no business impact", "P3 Medium", "P4 Low", "P5 Info"],
    ], [3, 1.2, 1.2, 1.2])

    f.finish()
    return f


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "SOC_Incident_Ticket_Template.pdf"
    form = build(out)
    print(f"Wrote {out}: {form.page} pages, {len(form.names)} fields")
