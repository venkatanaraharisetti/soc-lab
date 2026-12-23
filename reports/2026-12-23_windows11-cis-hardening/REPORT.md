# Windows 11 Endpoint Hardening: Progress Report

## Summary

I am hardening my personal Windows 11 laptop and measuring progress with Wazuh Security Configuration Assessment (SCA). In about 24 hours, the compliance score rose from **23% to 27%**, with **15 fewer failed checks**.

**Benchmark:** CIS Microsoft Windows 11 Enterprise Benchmark v3.0.0 (482 checks)

## Progress

| Stage | Passed | Failed | Not applicable | Score |
| --- | --- | --- | --- | --- |
| Baseline (exported results) | 114* | 363 | 5* | 23%* |
| 22 Dec 2026, scan 1 | 123 | 354 | 5 | 25% |
| 22 Dec 2026, scan 2 | 129 | 348 | 5 | 27% |

\* The export listed the 363 failed checks. The other baseline figures are calculated from the 482 total, assuming the same 5 checks were not applicable.

## Tools used

- **Wazuh SCA:** assessment and re-scanning
- **Local Group Policy Editor** (`gpedit.msc`): system and administrative template policies
- **Local Security Policy** (`secpol.msc`): account, audit and security options

## Scope and accepted risks

The benchmark is written for enterprise devices, and this is a personal laptop. I will apply the controls that make sense for personal use and document the ones I skip.

| Check ID | Control | Decision | Reason |
| --- | --- | --- | --- |
| 26008 | Block Microsoft accounts | Not applying | I sign in with a personal account |
| 26387 | Block consumer Microsoft account authentication | Not applying | Personal Microsoft services are needed |

Skipped checks still count as failed in Wazuh, so the score will not reach 100%.

## Next steps

- [ ] Continue with passwords and account lockout
- [ ] Review firewall logging and audit policy
- [ ] Record each further exception with its reason
- [ ] Re-scan and update the progress table

## Note

This score measures configuration compliance. It does not by itself show a reduction in software vulnerabilities or detected threats.
