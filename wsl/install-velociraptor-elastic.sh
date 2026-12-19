#!/bin/bash
# Velociraptor server (+ repacked Windows client MSI) and Elasticsearch/Kibana 9.x free tier, side by side with Wazuh.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
VER=v0.77.5
WIN=/mnt/c/Users/Venkata/Claud/soc-lab/windows
CREDS=/root/lab-creds.txt
: > $CREDS; chmod 600 $CREDS
rnd() { openssl rand -hex 12; }

# ================= Velociraptor =================
mkdir -p /opt/velo && cd /opt/velo
B=https://github.com/Velocidex/velociraptor/releases/download/$VER
curl -fsSLO $B/velociraptor-$VER-linux-amd64.gz
curl -fsSLO $B/velociraptor-$VER-linux-amd64.sig
curl -fsSLO $B/velociraptor-$VER-windows-amd64.msi
gunzip -f velociraptor-$VER-linux-amd64.gz
gpg --batch --keyserver hkps://keyserver.ubuntu.com --recv-keys 0572F28B4EF19A043F4CBBE0B22A7FB19CB6CFA1 >/dev/null 2>&1 \
  && gpg --batch --verify velociraptor-$VER-linux-amd64.sig velociraptor-$VER-linux-amd64 && echo "VELO SIG OK" || echo "VELO SIG NOT VERIFIED"
install -m 755 velociraptor-$VER-linux-amd64 /usr/local/bin/velociraptor

if [ ! -s /etc/velociraptor/server.config.yaml ]; then
  mkdir -p /etc/velociraptor
  velociraptor --nobanner config generate > /etc/velociraptor/server.config.yaml
  [ -s /etc/velociraptor/server.config.yaml ] || { echo "config generate produced empty file"; exit 1; }
fi
S=/etc/velociraptor/server.config.yaml
VP=$(rnd)
velociraptor --config $S user add admin "$VP" --role administrator
velociraptor --config $S config client > /etc/velociraptor/client.config.yaml
rm -rf /tmp/velo-deb; mkdir -p /tmp/velo-deb; velociraptor --config $S debian server --output /tmp/velo-deb
apt-get install -y -q /tmp/velo-deb/*.deb
systemctl enable --now velociraptor_server
velociraptor config repack --msi /opt/velo/velociraptor-$VER-windows-amd64.msi /etc/velociraptor/client.config.yaml $WIN/velociraptor-client.msi
printf "Velociraptor GUI: https://localhost:8889  (self-signed)\n  User: admin\n  Password: %s\n\n" "$VP" >> $CREDS

# ================= Elastic 9.x =================
curl -fsSL https://artifacts.elastic.co/GPG-KEY-elasticsearch | gpg --dearmor --yes -o /usr/share/keyrings/elastic.gpg
echo "deb [signed-by=/usr/share/keyrings/elastic.gpg] https://artifacts.elastic.co/packages/9.x/apt stable main" > /etc/apt/sources.list.d/elastic-9.x.list
apt-get update -qq
apt-get install -y -q elasticsearch kibana > /root/elastic-install.log 2>&1

ES=/etc/elasticsearch/elasticsearch.yml
grep -q '^http.port' $ES || printf "\nhttp.port: 9201\ntransport.port: 9301\nnetwork.host: 127.0.0.1\n" >> $ES
printf -- "-Xms1g\n-Xmx1g\n" > /etc/elasticsearch/jvm.options.d/heap.options
systemctl daemon-reload
systemctl enable --now elasticsearch
for i in $(seq 1 30); do curl -sk https://127.0.0.1:9201 -o /dev/null && break; sleep 5; done

EP=$(rnd); KP=$(rnd)
/usr/share/elasticsearch/bin/elasticsearch-reset-password -u elastic -i -b --url https://127.0.0.1:9201 <<<"$EP
$EP" >/dev/null
/usr/share/elasticsearch/bin/elasticsearch-reset-password -u kibana_system -i -b --url https://127.0.0.1:9201 <<<"$KP
$KP" >/dev/null

mkdir -p /etc/kibana/certs && cp /etc/elasticsearch/certs/http_ca.crt /etc/kibana/certs/ && chown -R kibana:kibana /etc/kibana/certs
K=/etc/kibana/kibana.yml
grep -q '^elasticsearch.hosts' $K || cat >> $K <<KCFG

server.host: "127.0.0.1"
server.port: 5601
elasticsearch.hosts: ["https://127.0.0.1:9201"]
elasticsearch.username: "kibana_system"
elasticsearch.password: "$KP"
elasticsearch.ssl.certificateAuthorities: ["/etc/kibana/certs/http_ca.crt"]
KCFG
systemctl enable --now kibana
printf "Kibana: http://localhost:5601\n  User: elastic\n  Password: %s\nElasticsearch API: https://localhost:9201 (same user)\n" "$EP" >> $CREDS

echo "=== status ==="
systemctl is-active velociraptor_server elasticsearch kibana
