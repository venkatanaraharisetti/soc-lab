#!/bin/bash
# Installs Suricata (Ubuntu repo) + Zeek (official OBS repo) on eth0 and feeds both to the local Wazuh manager.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
IFACE=eth0

# --- Suricata ---
apt-get install -y -q suricata jq
sed -i "s/^\(\s*- interface:\s*\).*/\1$IFACE/" /etc/suricata/suricata.yaml
sed -i "s/^LISTENMODE=.*/LISTENMODE=af-packet/; s/^IFACE=.*/IFACE=$IFACE/" /etc/default/suricata 2>/dev/null || true
suricata-update -q || suricata-update
systemctl enable --now suricata
systemctl restart suricata

# --- Zeek ---
echo 'deb http://download.opensuse.org/repositories/security:/zeek/xUbuntu_26.04/ /' > /etc/apt/sources.list.d/zeek.list
curl -fsSL https://download.opensuse.org/repositories/security:zeek/xUbuntu_26.04/Release.key | gpg --dearmor --yes -o /etc/apt/trusted.gpg.d/zeek.gpg
apt-get update -qq
apt-get install -y -q --no-install-recommends zeek
Z=/opt/zeek
sed -i "s/^interface=.*/interface=$IFACE/" $Z/etc/node.cfg
grep -q 'json-logs' $Z/share/zeek/site/local.zeek || echo '@load policy/tuning/json-logs.zeek' >> $Z/share/zeek/site/local.zeek
cat > /etc/systemd/system/zeek.service <<UNIT
[Unit]
Description=Zeek network monitor
After=network-online.target
[Service]
Type=forking
ExecStart=$Z/bin/zeekctl deploy
ExecStop=$Z/bin/zeekctl stop
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now zeek

# --- Feed both into Wazuh manager ---
C=/var/ossec/etc/ossec.conf
if ! grep -q suricata/eve.json $C; then
  sed -i '0,/<\/ossec_config>/s##  <localfile>\n    <log_format>json</log_format>\n    <location>/var/log/suricata/eve.json</location>\n  </localfile>\n  <localfile>\n    <log_format>json</log_format>\n    <location>/opt/zeek/logs/current/*.log</location>\n  </localfile>\n</ossec_config>#' $C
fi
systemctl restart wazuh-manager
echo "=== status ==="
systemctl is-active suricata zeek wazuh-manager
suricata -V; $Z/bin/zeek --version
