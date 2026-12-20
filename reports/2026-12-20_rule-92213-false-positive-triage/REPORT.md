# Triage Report: Wazuh Rule 92213 (T1105) — Investigating 73 Critical Alerts

| | |
|---|---|
| **Date** | 2026-12-20 |
| **Environment** | Windows 11 host + Sysmon + Wazuh agent 001, Wazuh manager `soc-lab` (WSL2 Ubuntu) |
| **Trigger** | 73 "critical" alerts (level 15) in the Wazuh dashboard within 24 hours, all rule **92213** |
| **Status** | Two alert groups triaged and judged benign. Tuning rules designed, **not yet deployed**. One high-severity alert still open. |
| **Skills shown** | Alert triage, Sysmon log pivoting, process-GUID correlation, false-positive validation, Wazuh custom rule design |

> **Sanitization note:** the lab's hostname and Windows username are replaced with `LAB-WIN11` and `labuser`. Hashes, GUIDs, timestamps and process IDs are unchanged.

---

## 1. Summary

After installing Wazuh and Sysmon in my home SOC lab, the dashboard showed **73 critical alerts**, and the count kept growing. Every one came from **rule 92213 — "Executable file dropped in folder commonly used by malware"** (MITRE T1105, Ingress Tool Transfer).

I investigated by pivoting from the Wazuh alert to the raw Sysmon event, using the process GUID, then verifying binaries and scheduled tasks on the host.

**Findings so far**

| Alert group | Process | File | Verdict |
|---|---|---|---|
| PowerShell script-policy test | `powershell.exe` | `Temp\__PSScriptPolicyTest_<random>.ps1` | Benign. A built-in PowerShell self-check. |
| Disk Cleanup | `cleanmgr.exe` | `Temp\{GUID}\VhdProvider.dll` | Benign. Windows' scheduled `SilentCleanup` task, which ran about 7 seconds before the file was written. |

Rule 92213 is too broad: it fires on any executable-type file written to a user Temp folder, so normal Windows behavior looks like malware delivery. The fix is **narrow, evidence-based tuning**. The rule stays active for everything else.

**Key lesson:** a shared rule ID is *not* proof of a false positive. Each alert group has to be proven benign on its own evidence.

---

## 2. Environment

| Component | Detail |
|---|---|
| SIEM | Wazuh 4.x (manager, indexer, dashboard) in WSL2 Ubuntu, manager name `soc-lab` |
| Endpoint telemetry | Wazuh agent 001 + Sysmon (Operational channel) on Windows 11 |
| Agents | 1 active, 0 disconnected |
| Time zones | Windows local time = UTC−7. Wazuh Discover displays browser-local time. The raw alert JSON shows a `-0600` offset. **Source of truth used in this report: UTC** (`data.win.system.systemTime`). |

---

## 3. Alert volume (last 24 hours)

![Wazuh overview: severity counts](images/02-wazuh-overview-24h-severity.png)

| Severity | Rule levels | Count |
|---|---|---|
| Critical | 15 or higher | **73** |
| High | 12–14 | **1** |
| Medium | 7–11 | 532 |
| Low | 0–6 | 727 |

![Discover: rule.id 92213 with 73 hits and time histogram](images/01-discover-rule-92213-73-hits.png)

The Discover histogram (30-minute buckets, local time) shows the alerts arriving in bursts. Counts are read from the chart:

| Window (local) | ≈ Alerts |
|---|---|
| 11:30–12:00 | 6 |
| 12:00–12:30 | 1 |
| 13:30–14:00 | 21 |
| 14:00–14:30 | 4 |
| 16:30–17:00 | 10 |
| **04:00–04:30** | **28** |
| 06:00–06:30 | 3 |
| **Total** | **73** |

The largest burst (04:00–04:30) contains the Disk Cleanup alert investigated below. The 06:00–06:30 burst contains the PowerShell alert.

---

## 4. Method

1. **Read the alert.** Note the process image, user, target file and rule.
2. **Pivot on the process GUID.** Search `data.win.eventdata.processGuid` in Wazuh and in the Sysmon log to find the parent process and command line.
3. **Verify the binary.** `Get-AuthenticodeSignature` on the process and on any file it touches.
4. **Verify the trigger.** Is there a legitimate reason the process ran at that moment (scheduled task, user action)?
5. **Check for follow-on activity.** Child processes, network connections, unsigned DLL loads.
6. **Decide and document.** Benign or escalate, with evidence.
7. **Tune narrowly.** Only after steps 1–6 pass for that specific group.

### Pitfall caught along the way: process GUID mismatch

A Sysmon DNS event (Event ID 22, `chrome.exe` resolving `www.google.com`) was pulled up during the investigation. Its process GUID `{…-d5f6-6b27-dc15-…}` (PID 22084) differs from the alert's GUID `{…-b8f3-6b27-8714-…}` (PID 17580), and it occurred about three hours later. It was **unrelated** and was set aside. Always confirm the GUID matches before correlating events.

---

## 5. Alert group A — PowerShell script-policy test file

### Alert data

| Field | Value |
|---|---|
| Rule | 92213, level 15, MITRE T1105 (Ingress Tool Transfer) |
| Sysmon event | Event ID 11 (FileCreate) |
| Image | `C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe` |
| Target file | `C:\Users\labuser\AppData\Local\Temp\__PSScriptPolicyTest_cz1iilf5.vzp.ps1` |
| User | `LAB-WIN11\labuser` |
| Process GUID / PID | `{59474a67-d6c8-6b27-3116-000000003700}` / 19600 |
| Event time (UTC) | 2026-12-20 13:23:20.728 |

### Analysis

- `__PSScriptPolicyTest_*.ps1` is a file PowerShell writes to `%TEMP%` at startup to test whether script execution is allowed, and removes immediately. Every PowerShell launch can produce one. This explains why the alert count kept climbing as I worked.
- The process image is the genuine `System32` path and runs as my own account.
- The file no longer exists, which fits a self-cleaning test file and not a dropped payload.

### Verification

```powershell
Get-AuthenticodeSignature C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe
```

| Result | Value |
|---|---|
| Status | **Valid** |
| Signer certificate thumbprint | `58FD671E2D4D200CE92D6E799EC70DF96E6D2664` |

### Verdict

**False positive (benign activity, over-broad detection).** Tuning is justified for this exact filename pattern from this exact binary.

---

## 6. Alert group B — Disk Cleanup (`cleanmgr.exe`)

### Alert data

| Field | Value |
|---|---|
| Rule | 92213, level 15, MITRE T1105 |
| Sysmon event | Event ID 11 (FileCreate), RuleName `DLL` |
| Image | `C:\Windows\system32\cleanmgr.exe` |
| Target file | `C:\Users\labuser\AppData\Local\Temp\AFF5C403-5BA4-4BC1-A48A-357D84254CB9\VhdProvider.dll` |
| User | `LAB-WIN11\labuser` |
| Process GUID / PID | `{59474a67-b8f3-6b27-8714-000000003700}` / 17580 |
| Event time (UTC) | 2026-12-20 11:16:22.896 |
| Wazuh alert (UTC) | 2026-12-20 11:16:27.974 |

### Analysis

The alert fired at 04:16 AM local time. The question was whether Windows ran Disk Cleanup on its own schedule or something else launched it.

```powershell
Get-ScheduledTaskInfo -TaskPath "\Microsoft\Windows\DiskCleanup\" -TaskName "SilentCleanup"
```

| Field | Value |
|---|---|
| LastRunTime | 2026-12-20 **4:16:16 AM** (local) = 11:16:16 UTC |
| LastTaskResult | 0 (success) |
| NumberOfMissedRuns | 0 |

The `SilentCleanup` task started **about 7 seconds before** `cleanmgr.exe` wrote the DLL (11:16:16 → 11:16:22.9 UTC). Disk Cleanup's component cleanup uses DISM, which extracts its provider DLLs into a random-GUID folder under `%TEMP%`.

### Verification

```powershell
Get-AuthenticodeSignature C:\Windows\System32\cleanmgr.exe
Get-AuthenticodeSignature C:\Windows\System32\Dism\VhdProvider.dll
Get-FileHash              C:\Windows\System32\Dism\VhdProvider.dll
```

| Item | Signature status | Detail |
|---|---|---|
| `cleanmgr.exe` | **Valid** | thumbprint `745A64E580C00EE694639E92FC9C8AC1BEAC5E5D` |
| `System32\Dism\VhdProvider.dll` | **Valid** | thumbprint `8870483E0E833965A53F422494F1614F79286851` |
| `VhdProvider.dll` SHA-256 | | `F204BB5FE223A10DB28E3585E2EE2A0226ADBC96FD32FE0AA9AD04FF45060AC5` |

Additional observation (analyst-reported): no further suspicious Sysmon events were seen for the `cleanmgr.exe` process after the file creation, and the temporary copy had already been deleted by the cleanup.

### Limitations

- The checks were run on the **System32 original** of `VhdProvider.dll`, because the temporary copy had been deleted. This shows the source file is a valid Microsoft-signed component. It does not prove the dropped copy was byte-identical.
- `Get-AuthenticodeSignature` output here shows thumbprints and status, not the signer's subject name. A follow-up with `| Select-Object -ExpandProperty SignerCertificate | Select Subject` would record "Microsoft" explicitly.
- `SilentCleanup` is a known target for UAC-bypass abuse (MITRE T1548.002). The benign verdict rests on the signatures, the task timing, and the absence of follow-on activity. These are worth rechecking with a child-process search on the GUID (`data.win.eventdata.parentProcessGuid`).

### Verdict

**False positive (benign activity, over-broad detection):** the file creation was caused by a Windows scheduled maintenance task.

---

## 7. Open item — high-severity alert (rule 61640)

| Field | Value |
|---|---|
| Rule | 61640, level 12, "Sysmon - Suspicious Process - explorer.exe", MITRE T1055 |
| Sysmon event | Event ID 1 (Process Create) |
| Image | `C:\Windows\explorer.exe`, command line `explorer.exe /LOADSAVEDWINDOWS` |
| Parent | `C:\Windows\System32\WerFault.exe` (`werfault.exe /h /shared … /t 14788 /p 7184`) |
| Integrity / user | Medium / `LAB-WIN11\labuser` |
| SHA-256 | `2E303B5E8791F2538B5B89542D50A6215C4D9BA4075DDDD9B0A91F635327A2B7` |
| Event time (UTC) | 2026-12-20 14:01:23.363 |

**Preliminary reading:** `/LOADSAVEDWINDOWS` with `WerFault.exe` as the parent is the pattern of Windows restarting Explorer after a crash. This is consistent with benign behavior, but the verdict is **not yet recorded**. To close it:

1. Find the crash in the Application log (`Event ID 1000/1001`, faulting module `explorer.exe`) around 14:01 UTC.
2. Verify `explorer.exe` signature and compare the SHA-256 above with a known-good hash.
3. Look for any child processes of `{59474a67-dfb3-6b27-ee16-000000003700}`.

---

## 8. Data-quality note: the "exclude PowerShell" filter did not work

The Discover filter `NOT data.win.eventdata.targetFilename: __PSScriptPolicyTest_` returned **73 hits**, the same as the total number of critical alerts. That means it excluded nothing: the filter was an **exact-value match**, and no file is named exactly `__PSScriptPolicyTest_`.

The correct form is a wildcard:

```
rule.id: 92213 AND NOT data.win.eventdata.targetFilename: *__PSScriptPolicyTest_*
```

As a result, the **exact split between PowerShell test files and other alerts is still to be quantified**, and the figures in section 3 are totals only.

---

## 9. Next step — detection tuning (planned, not yet deployed)

**Principle:** exclude only the verified benign pattern, matched on process *and* file path, so rule 92213 still catches everything else. Both rules start at **level 3** (still searchable) for a trial period before any decision to silence them completely.

> **Rule ID note:** this lab's `rules/wazuh_local_rules.xml` already uses IDs 100001, 100100, 100101 and 100200–100204. The new rules use **100300 and 100301**.

```xml
<group name="lab_tuning,sysmon,windows,">

  <!-- Group A: PowerShell script-policy test file -->
  <rule id="100300" level="3">
    <if_sid>92213</if_sid>
    <field name="win.eventdata.image" type="pcre2">(?i)\\WindowsPowerShell\\v1\.0\\powershell\.exe$</field>
    <field name="win.eventdata.targetFilename" type="pcre2">(?i)\\AppData\\Local\\Temp\\__PSScriptPolicyTest_[a-z0-9]+\.[a-z0-9]+\.ps1$</field>
    <description>Known benign: PowerShell script policy test file (tuned FP of 92213)</description>
  </rule>

  <!-- Group B: Disk Cleanup / DISM provider DLL extraction -->
  <rule id="100301" level="3">
    <if_sid>92213</if_sid>
    <field name="win.eventdata.image" type="pcre2">(?i)\\Windows\\system32\\cleanmgr\.exe$</field>
    <field name="win.eventdata.targetFilename" type="pcre2">(?i)\\AppData\\Local\\Temp\\[0-9A-F]{8}(-[0-9A-F]{4}){3}-[0-9A-F]{12}\\[A-Za-z]+Provider\.dll$</field>
    <description>Known benign: Disk Cleanup DISM provider DLL extraction (tuned FP of 92213)</description>
  </rule>

</group>
```

### Deployment checklist

- [ ] Back up the live file (`/var/ossec/etc/rules/local_rules.xml`) on the manager in WSL.
- [ ] Add the rules above and keep `rules/wazuh_local_rules.xml` in this repo in sync.
- [ ] Syntax check: `/var/ossec/bin/wazuh-analysisd -t`
- [ ] Test with `wazuh-logtest` using the three sample events from this report. Expect 100300 / 100301 instead of 92213.
- [ ] Restart the manager: `systemctl restart wazuh-manager`
- [ ] Verify live: open PowerShell on the host and confirm new events show rule 100300 at level 3, with no new level-15 alerts.
- [ ] Re-run the Discover query with the wildcard filter (section 8) and triage whatever remains.
- [ ] Close the open item (section 7).
- [ ] Review again after 2–4 weeks. Confirm 92213 still fires for non-matching files before moving the rules to level 0.

**Rollback:** restore the backup and restart the manager.

---

## 10. Lessons learned

1. **Same rule ID ≠ same cause.** Group alerts by process and file, then judge each group.
2. **Correlate on the process GUID**, and check that it actually matches before trusting a related-looking event.
3. **Verify, don't assume.** Signatures, scheduled-task history and timing turned "suspicious" into "explained".
4. **State your limits.** The temporary DLL was gone, so the checks were on the System32 original.
5. **Tune narrowly.** A broad exclusion such as "ignore `.ps1` in Temp" would blind the detection to real attacks.
6. **Check your own filters.** The exact-match filter looked right but excluded nothing, and the unchanged hit count gave it away.
7. **Use unused rule IDs.** Check existing local rules before adding custom ones.

---

## Appendix — queries and commands used

**Wazuh Discover (DQL)**

```
rule.id: 92213
rule.id: 92213 AND NOT data.win.eventdata.targetFilename: *__PSScriptPolicyTest_*
data.win.eventdata.processGuid: "{59474a67-b8f3-6b27-8714-000000003700}"
data.win.eventdata.parentProcessGuid: "{59474a67-b8f3-6b27-8714-000000003700}"
data.win.eventdata.targetFilename: *AFF5C403-5BA4-4BC1-A48A-357D84254CB9*
```

**PowerShell (elevated)**

```powershell
Get-AuthenticodeSignature C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe
Get-AuthenticodeSignature C:\Windows\System32\cleanmgr.exe
Get-AuthenticodeSignature C:\Windows\System32\Dism\VhdProvider.dll
Get-FileHash              C:\Windows\System32\Dism\VhdProvider.dll
Get-ScheduledTaskInfo -TaskPath "\Microsoft\Windows\DiskCleanup\" -TaskName "SilentCleanup"
```

**ATT&CK references:** T1105 Ingress Tool Transfer (rule 92213), T1548.002 Bypass User Account Control (SilentCleanup consideration), T1055 Process Injection (rule 61640 mapping).
