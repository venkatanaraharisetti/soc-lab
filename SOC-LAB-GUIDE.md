# SOC Lab: Operator Guide

How to get into Ubuntu, find the data from each tool, see it all in one place, and write detection rules.
Every command here was tested on this lab on 2026-12-19.

---

## 1. How the data flows

```
WINDOWS PC (DESKTOP-AHG4TD7)                         UBUNTU / WSL2 (soc-lab)
──────────────────────────                           ─────────────────────────────────────────────
Sysmon ─► Windows Event Log ─┐                       Suricata ─► /var/log/suricata/eve.json ─┐
Security/System/App logs ────┼─► Wazuh agent ──TCP 1514──►                                   │
File changes, inventory ─────┘                       Zeek ─────► /opt/zeek/logs/current/*.log ┤
                                                                                              ▼
                                                     WAZUH MANAGER: decoders ─► rules ─► alerts
                                                        │  /var/ossec/logs/alerts/alerts.json
                                                        ▼
                                                     WAZUH INDEXER (database) ─► WAZUH DASHBOARD
                                                                                 https://localhost
```

- **Wazuh is where everything comes together.** Sysmon arrives through the agent; Suricata and Zeek are read from their log files.
- **Only events that match a rule at level 3 or higher are kept** as alerts. That's why Zeek needed custom rules (section 6) before any of its data showed up.

---

## 2. Getting into Ubuntu

### Opening a shell (no login script needed)

WSL signs you in automatically as **`venkata`**. Any one of these works:

| Method | How |
|---|---|
| Start menu | Type **Ubuntu** → Enter |
| Windows Terminal | Click the **˅** next to the tab → **Ubuntu** |
| Any PowerShell | `wsl` |
| Straight to a root shell | `wsl -u root` (no password) |

You'll see a prompt like `venkata@soc-lab:~$`.

### Admin rights inside Ubuntu

The logs are owned by root. Choose one:
- Put `sudo` in front of a command; it asks for **the password you created when Ubuntu was installed**.
- `sudo -i` gives you a root shell (`root@soc-lab:~#`). Type `exit` to leave it.
- The `soc` helper (section 3) runs sudo for you.

### Moving files between Windows and Ubuntu

| From | Path |
|---|---|
| Ubuntu → your C: drive | `/mnt/c/Users/Venkata/...` |
| Windows Explorer → Ubuntu files | `\\wsl$\Ubuntu\` (for example `\\wsl$\Ubuntu\var\log\suricata`) |

### Starting and stopping the lab

| Action | Command |
|---|---|
| Stop everything (frees up to 10 GB RAM) | In PowerShell: `wsl --shutdown` |
| Start it again | Open Ubuntu, or run `wsl`. All services start on their own after about 2 minutes. |
| Check one service | `systemctl status wazuh-manager` |
| Restart one service | `sudo systemctl restart suricata` |

### Linux commands you'll use constantly

| Command | What it does |
|---|---|
| `tail -n 50 FILE` | Last 50 lines of a file |
| `tail -f FILE` | Follow a file live (Ctrl+C to stop) |
| `less FILE` | Scroll through a file (`/text` searches, `q` quits) |
| `grep -i text FILE` | Find lines containing text |
| `jq . FILE` | Pretty-print JSON |
| `jq -r '.field' FILE` | Pull out one field |
| `nano FILE` | Simple editor (Ctrl+O saves, Ctrl+X exits) |
| `wc -l FILE` | Count lines |

---

## 3. The `soc` helper command

Installed at `/usr/local/bin/soc`; the source is `soc-lab\wsl\soc`. Run `soc help` to see this list.

| Command | Shows |
|---|---|
| `soc status` | All 8 services, plus Wazuh agents (000 = Ubuntu, 001 = your PC) |
| `soc urls` | Dashboard addresses and where the logins are |
| `soc alerts 30` | Last 30 Wazuh alerts from every source |
| `soc high` | Only alerts at level 7 or higher, the ones worth investigating |
| `soc top` | Which rules fire most often (use it to find noise to tune) |
| `soc sysmon 20` | Windows Sysmon events: event ID, rule, process, command line |
| `soc suricata 20` | Suricata IDS alerts: severity, source → destination, signature |
| `soc suricata-events` | Count of each Suricata record type (alert, dns, tls, flow…) |
| `soc zeek conn 20` | Zeek connections; also `dns`, `http`, `ssl`, `files`, `weird` |
| `soc follow` | Live stream of new alerts. Leave it open while you test. |
| `soc search 1.1.1.1` | Search every alert for an IP, process, user or rule ID |
| `soc rules` | Edit custom Wazuh rules → check them → restart |
| `soc logtest` | Interactive Wazuh rule tester |
| `soc reload` | Check Wazuh rules and restart the manager |
| `soc suricata-rules` | Edit custom Suricata rules → test → reload |

---

## 4. Each tool in detail

### 4.1 Wazuh (manager, indexer, dashboard)

**Files in Ubuntu (root only):**

| File | Contents |
|---|---|
| `/var/ossec/logs/alerts/alerts.json` | Every alert as one JSON line. This is the main data. |
| `/var/ossec/logs/alerts/alerts.log` | The same alerts in a human-readable format |
| `/var/ossec/logs/ossec.log` | Wazuh's own health and error log |
| `/var/ossec/etc/ossec.conf` | Main config (log sources, modules) |
| `/var/ossec/etc/rules/local_rules.xml` | **Your custom rules** |
| `/var/ossec/ruleset/rules/` | The ~4,000 built-in rules. Read them, don't edit them. |

**Useful raw commands:**

```bash
sudo tail -f /var/ossec/logs/alerts/alerts.log                    # watch alerts arrive
sudo jq -c 'select(.rule.level>=10)' /var/ossec/logs/alerts/alerts.json | tail
sudo /var/ossec/bin/agent_control -l                              # list agents
sudo /var/ossec/bin/agent_control -i 001                          # details of your PC's agent
```

**In the dashboard (https://localhost):**
- **Threat Hunting:** all alerts, with charts.
- **Discover:** raw search over the `wazuh-alerts-*` index. Useful searches:

| Search (type in the search bar) | Finds |
|---|---|
| `agent.name:DESKTOP-AHG4TD7` | Only your Windows PC |
| `rule.level >= 10` | High severity |
| `rule.groups:sysmon` | Sysmon events |
| `data.win.system.eventID:1` | Sysmon process creation |
| `rule.groups:suricata` | Suricata alerts |
| `rule.groups:lab_zeek` | Zeek events (from your custom rules) |
| `rule.id:100100` | One specific rule |

- **MITRE ATT&CK:** alerts mapped to attacker techniques.
- **Configuration Assessment:** CIS Windows 11 benchmark results.
- **Vulnerability Detection:** known vulnerabilities in installed software.
- **File Integrity Monitoring:** changes to watched files and registry keys.

**Alert levels:**

| Level | Meaning |
|---|---|
| 0 | Matched but not stored |
| 3–6 | Low: informational and policy events |
| 7–9 | Medium: investigate |
| 10–12 | High: likely attack behavior |
| 13–15 | Critical |

### 4.2 Sysmon (runs on Windows; read it on Windows or through Wazuh)

**On Windows** (needs an Administrator window; a normal one gets "unauthorized operation"):
- **Event Viewer:** Applications and Services Logs → Microsoft → Windows → Sysmon → Operational.
- **PowerShell (Admin):**
  ```powershell
  Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-Sysmon/Operational'; Id=1} -MaxEvents 10 | Format-List TimeCreated, Message
  ```
  Change `Id=1` to `3` for network connections, `11` for files, `22` for DNS.

**Through Wazuh** (no admin needed): `soc sysmon`, or search `rule.groups:sysmon` in the dashboard.

**Field names in Wazuh:**

| Sysmon field | Wazuh field |
|---|---|
| EventID | `data.win.system.eventID` |
| Image (the program) | `data.win.eventdata.image` |
| CommandLine | `data.win.eventdata.commandLine` |
| ParentImage | `data.win.eventdata.parentImage` |
| User | `data.win.eventdata.user` |
| Hashes | `data.win.eventdata.hashes` |
| DestinationIp / Port (EID 3) | `data.win.eventdata.destinationIp` / `destinationPort` |
| QueryName (EID 22) | `data.win.eventdata.queryName` |
| TargetImage (EID 10) | `data.win.eventdata.targetImage` |

**Config:** `soc-lab\windows\sysmonconfig.xml`. To apply changes, run this in an Admin window:

```powershell
C:\Windows\Sysmon64.exe -c C:\Users\Venkata\Claud\soc-lab\windows\sysmonconfig.xml
```

### 4.3 Suricata (Ubuntu)

**Files:**

| File | Contents |
|---|---|
| `/var/log/suricata/eve.json` | Everything, as JSON: alerts, dns, http, tls, flow, fileinfo, stats |
| `/var/log/suricata/fast.log` | Alerts only, one line each. Quickest to read. |
| `/var/log/suricata/suricata.log` | Engine messages: rules loaded, errors |
| `/etc/suricata/suricata.yaml` | Main config: interface `eth0`, rule files |
| `/var/lib/suricata/rules/suricata.rules` | ~53,000 ET Open rules, managed by `suricata-update`. Don't edit. |
| `/etc/suricata/rules/local.rules` | **Your custom rules** |

**Useful raw commands:**

```bash
sudo tail -f /var/log/suricata/fast.log
sudo jq -c 'select(.event_type=="alert") | {t:.timestamp, sig:.alert.signature, src:.src_ip, dst:.dest_ip}' /var/log/suricata/eve.json | tail
sudo jq -c 'select(.event_type=="dns")' /var/log/suricata/eve.json | tail -5      # DNS seen by Suricata
sudo jq -c 'select(.event_type=="tls") | .tls.sni' /var/log/suricata/eve.json | sort | uniq -c | sort -rn | head
sudo suricata-update && sudo systemctl restart suricata                            # refresh community rules
```

**In Wazuh:** `rule.groups:suricata`. Fields look like `data.alert.signature`, `data.src_ip`, `data.dest_ip`.

### 4.4 Zeek (Ubuntu)

**Files:** `/opt/zeek/logs/current/` holds the live JSON logs. Every hour Zeek moves them into a compressed folder `/opt/zeek/logs/YYYY-MM-DD/`.

| Log | One line per… |
|---|---|
| `conn.log` | Connection: IPs, ports, protocol, duration, bytes, state |
| `dns.log` | DNS query and its answers |
| `http.log` | HTTP request: method, host, URL, status, user agent |
| `ssl.log` | TLS session: server name (SNI), version |
| `files.log` | File seen on the network (type, hashes) |
| `weird.log` | Protocol anomaly |
| `notice.log` | Something Zeek scripts flag (scans and similar) |

**Useful raw commands:**

```bash
sudo /opt/zeek/bin/zeekctl status
jq -r '.query' /opt/zeek/logs/current/dns.log | sort | uniq -c | sort -rn | head      # top domains
jq -r '.["id.resp_h"]' /opt/zeek/logs/current/conn.log | sort | uniq -c | sort -rn | head   # top destinations
zcat /opt/zeek/logs/2026-12-19/conn.*.gz | jq -c . | head                         # older logs
sudo systemctl restart zeek                                                        # after config changes
```

**Config:**
- `/opt/zeek/etc/node.cfg`: the network interface.
- `/opt/zeek/share/zeek/site/local.zeek`: scripts. JSON logging and `ignore_checksums` are set here.

**In Wazuh:** `rule.groups:lab_zeek`. Zeek only appears through your custom rules 100200–100204, because Wazuh has no built-in Zeek rules.

### 4.5 Velociraptor and Elastic (short version)

- **Velociraptor (https://localhost:8889):** search for client `DESKTOP-AHG4TD7` → **Collected Artifacts** → **+** → choose an artifact, for example `Windows.System.Pslist`, `Windows.Sys.Autoruns` or `Windows.Network.Netstat` → Launch.
- **Kibana (http://localhost:5601):** running, but nothing feeds it yet.

---

## 5. Seeing it all together

Investigating one incident across tools works like this:
1. **Start from an alert:** `soc high`, or the dashboard filtered to `rule.level >= 7`.
2. **Write down the time, host, process and any IP.**
3. **Pivot to the endpoint:** `soc search <process or IP>`, or in Discover: `data.win.eventdata.image:*powershell*`. Look for the parent process (EID 1), network connections (EID 3) and DNS lookups (EID 22) within ±5 minutes.
4. **Pivot to the network:** `soc zeek conn` / `soc zeek dns` for the same IP and time, and `soc suricata` for signatures.
5. **Collect evidence:** run Velociraptor artifacts on the host.
6. **Write it up:** timeline, ATT&CK technique, the detection that caught it, any gaps.

**Optional: keep every event, not just alerts.** Set `<logall_json>yes</logall_json>` in `/var/ossec/etc/ossec.conf` to store all events in `/var/ossec/logs/archives/archives.json`. It's useful for hunting, but uses a lot more disk.

---

## 6. Applying rules

### 6.1 Wazuh rules: the main way to detect things

**Process:**
1. Edit the file: `soc rules`.
2. Test with a sample log line: `soc logtest`.
3. Check and restart: `soc reload`.
4. Trigger the activity for real.
5. Confirm with `soc search <rule id>`.

**How a rule is built:**

```xml
<group name="lab_sysmon,windows,sysmon,">          <!-- groups = tags you can search on -->
  <rule id="100100" level="10">                    <!-- custom IDs: 100000-120000 -->
    <if_group>sysmon_event1</if_group>             <!-- parent: built-in Sysmon process-create group -->
    <field name="win.eventdata.image" type="pcre2">(?i)\\whoami\.exe$</field>   <!-- regex on a field -->
    <description>LAB: whoami executed by $(win.eventdata.user)</description>    <!-- $(field) inserts values -->
    <mitre><id>T1033</id></mitre>                   <!-- ATT&CK mapping shown in the dashboard -->
  </rule>
</group>
```

| Building block | Meaning |
|---|---|
| `<if_sid>N</if_sid>` | Only check this rule when rule N has already matched |
| `<if_group>` | Same idea, but for any rule in a group |
| `<field name="x">` | Regex test on a decoded field. Add `type="pcre2"` for full regex such as `(?i)` |
| `<match>` | Regex on the raw log text |
| `<frequency>` + `<timeframe>` | Fire when something repeats N times within T seconds |
| `<same_field>` | Count repeats only when this field has the same value |
| `<options>no_full_log</options>` | Keep the stored alert small |

**Rules already in your lab (all tested live):**

| ID | Level | Fires on | Source |
|---|---|---|---|
| 100100 | 10 | `whoami.exe` run (account discovery, T1033) | Sysmon EID 1 |
| 100101 | 12 | Any process opening LSASS (credential dumping, T1003.001) | Sysmon EID 10 |
| 100200 | 0 | Base rule for every Zeek record (not stored) | Zeek |
| 100201 | 3 | Zeek "weird" protocol anomalies | Zeek |
| 100202 | 8 | Zeek notices | Zeek |
| 100203 | 5 | DNS lookups of risky TLDs (.zip .top .xyz .tk .click .ru) | Zeek |
| 100204 | 5 | HTTP from curl, wget, python-requests or PowerShell | Zeek |

**Exercise 1: detect `net user` / `net group` (T1087).** Add this inside the `lab_sysmon` group:

```xml
  <rule id="100102" level="8">
    <if_group>sysmon_event1</if_group>
    <field name="win.eventdata.commandLine" type="pcre2">(?i)\bnet1?(\.exe)?\s+(user|group|localgroup)\b</field>
    <description>LAB: account enumeration via net: $(win.eventdata.commandLine)</description>
    <mitre><id>T1087</id></mitre>
  </rule>
```

Run `soc reload`, then run `net user` in a Windows command prompt, then `soc search 100102`.

**Exercise 2: password guessing (T1110), using frequency.** Windows failed logons hit built-in rule 60122:

```xml
  <rule id="100103" level="10" frequency="5" timeframe="120">
    <if_matched_sid>60122</if_matched_sid>
    <same_field>win.eventdata.targetUserName</same_field>
    <description>LAB: 5+ failed logons for $(win.eventdata.targetUserName) in 2 minutes</description>
    <mitre><id>T1110</id></mitre>
  </rule>
```

Test it by typing a wrong password 5 times, for example with `runas /user:%COMPUTERNAME%\test cmd` against a test account.

### 6.2 Suricata rules: network signatures

**Process:** `soc suricata-rules` (edits the file, tests it, reloads Suricata), then generate the traffic, then `soc suricata`.

**How a rule is built:**

```
alert  http  any any  ->  any any  (msg:"LAB curl User-Agent seen"; flow:established,to_server;
       http.user_agent; content:"curl/"; startswith; classtype:policy-violation; sid:1000002; rev:1;)
 │      │     │         │            │                                          │            │
action proto  src     dst        message + what to match in the traffic          unique ID    version
```

**Your lab rules (both tested live):**

| SID | Fires on |
|---|---|
| 1000001 | Any ping (ICMP echo request) |
| 1000002 | HTTP requests with a `curl/` user agent |

**Exercise: DNS lookup of a test domain.**

```
alert dns any any -> any any (msg:"LAB DNS query for evil-lab-test.com"; dns.query; content:"evil-lab-test.com"; nocase; sid:1000003; rev:1;)
```

Trigger it in Ubuntu with `nslookup evil-lab-test.com`.

**To silence a noisy community rule:** add its SID to `/etc/suricata/disable.conf`, then run `sudo suricata-update && sudo systemctl restart suricata`.

### 6.3 Sigma rules: vendor-neutral detections

Sigma rules are YAML. You have 3,302 of them in `soc-lab\sigma-rules\rules`.

**To convert them, use PowerShell on Windows:**

```powershell
$S = "C:\Users\Venkata\Claud\soc-lab"
& "$S\sigma-venv\Scripts\sigma.exe" list targets
& "$S\sigma-venv\Scripts\sigma.exe" convert -t opensearch_lucene -p sysmon "$S\sigma-rules\rules\windows\process_creation\proc_creation_win_whoami_all_execution.yml"
```

**Important: field names differ.** Sigma uses Sysmon names (`Image`, `CommandLine`), but Wazuh stores `data.win.eventdata.image`, `data.win.eventdata.commandLine`. So:
1. **For Wazuh:** read the Sigma rule's logic and rewrite it as a Wazuh XML rule using the field table in 4.2. Put a comment with the original Sigma rule ID in it. This makes good portfolio content.
2. **For hunting in Discover:** convert the rule, then rename the fields in the query (`Image` → `data.win.eventdata.image` and so on).
3. **For Elastic later:** Elastic's own field names (ECS) work directly with the Sigma Elasticsearch backend.

---

## 7. A 15-minute practice loop

1. In Ubuntu, start `soc follow` and leave it running.
2. On Windows, run: `whoami /all`, `net user`, `ipconfig /all`, `nslookup example.com`.
3. In Ubuntu, run: `curl http://example.com`, `ping -c 3 1.1.1.1`.
4. Watch the alerts appear. Then run `soc sysmon`, `soc zeek dns`, `soc suricata`.
5. Find something not detected → write a rule → `soc logtest` → `soc reload` → repeat step 2 → confirm.
6. Note the command, the logs it produced, the rule, and any false positives. Each pass becomes a portfolio entry.

---

## 8. Fixes made while building this guide

| Problem | Fix |
|---|---|
| Zeek data reached Wazuh but made 0 alerts | Added rules 100200–100204 |
| Zeek dropped packets because WSL's virtual network card leaves checksums unfilled (HTTP requests had no method or host) | Added `redef ignore_checksums = T;` to `local.zeek` |
| Suricata had no place for custom rules | Created `/etc/suricata/rules/local.rules` and added it to `suricata.yaml` |
| Suricata's `-q` option is a packet-queue setting, not "quiet" | Tests now use only `suricata -T -c /etc/suricata/suricata.yaml` |
