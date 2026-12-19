#!/bin/bash
# Snapshot recent lab logs and the custom detection rules into the Windows lab folder.
# Usage (as root):  export-logs.sh <dest-dir> <rules-dir> [lines]
# Normally started by "Export Logs.bat" on Windows.
set -eu
DEST="$1"; RULES="$2"; N="${3:-2000}"
mkdir -p "$DEST/wazuh" "$DEST/suricata" "$DEST/zeek" "$RULES"

# Wazuh alerts (JSON, one alert per line)
tail -n "$N" /var/ossec/logs/alerts/alerts.json > "$DEST/wazuh/alerts.json"

# Suricata: alert events only from eve.json, plus the short fast.log
grep '"event_type":"alert"' /var/log/suricata/eve.json | tail -n "$N" > "$DEST/suricata/eve-alerts.json" || true
tail -n "$N" /var/log/suricata/fast.log > "$DEST/suricata/fast.log"

# Zeek: keep the header lines so the TSV columns stay readable
for f in conn dns http ssl notice weird files; do
  src="/opt/zeek/logs/current/$f.log"
  [ -f "$src" ] || continue
  { grep '^#' "$src" | head -n 8; tail -n "$N" "$src" | grep -v '^#'; } > "$DEST/zeek/$f.log"
done

# Custom rules currently loaded in the lab
cp /var/ossec/etc/rules/local_rules.xml "$RULES/wazuh_local_rules.xml"
cp /etc/suricata/rules/local.rules      "$RULES/suricata_local.rules"

# Summary for the ticket's evidence section
{
  echo "SOC lab log export"
  echo "Exported (UTC): $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "Lab host:       $(hostname)"
  echo "Lines per file: last $N"
  echo
  echo "SHA256 of each exported file:"
  (cd "$DEST" && find . -type f ! -name SUMMARY.txt -print0 | sort -z | xargs -0 sha256sum)
  echo
  echo "Line counts:"
  (cd "$DEST" && find . -type f ! -name SUMMARY.txt -print0 | sort -z | xargs -0 wc -l)
} > "$DEST/SUMMARY.txt"

echo "Exported to $DEST"
