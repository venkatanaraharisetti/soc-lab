set -e
W=/mnt/c/Users/Venkata/Claud/soc-lab/wsl
tr -d '\r' < $W/soc > /usr/local/bin/soc && chmod 755 /usr/local/bin/soc

# --- Suricata custom rules file ---
R=/etc/suricata/rules/local.rules; mkdir -p /etc/suricata/rules
[ -f $R ] || cat > $R <<'SR'
# Custom lab Suricata rules - sid range 1000000-1999999
alert icmp any any -> any any (msg:"LAB ICMP echo request (ping)"; itype:8; classtype:misc-activity; sid:1000001; rev:1;)
alert http any any -> any any (msg:"LAB curl User-Agent seen"; flow:established,to_server; http.user_agent; content:"curl/"; startswith; classtype:policy-violation; sid:1000002; rev:1;)
SR
grep -q "$R" /etc/suricata/suricata.yaml || sed -i "s#^  - suricata.rules#  - suricata.rules\n  - $R#" /etc/suricata/suricata.yaml
suricata -T -c /etc/suricata/suricata.yaml && systemctl restart suricata

# --- Wazuh custom rules ---
L=/var/ossec/etc/rules/local_rules.xml
grep -q 'name="lab_sysmon' $L || cat >> $L <<'WR'

<!-- ===================== LAB: Sysmon (Windows) ===================== -->
<group name="lab_sysmon,windows,sysmon,">
  <rule id="100100" level="10">
    <if_group>sysmon_event1</if_group>
    <field name="win.eventdata.image" type="pcre2">(?i)\\whoami\.exe$</field>
    <description>LAB: whoami executed by $(win.eventdata.user) - account discovery</description>
    <mitre><id>T1033</id></mitre>
  </rule>
  <rule id="100101" level="12">
    <if_group>sysmon_event_10</if_group>
    <field name="win.eventdata.targetImage" type="pcre2">(?i)\\lsass\.exe$</field>
    <description>LAB: $(win.eventdata.sourceImage) opened LSASS memory - possible credential dumping</description>
    <mitre><id>T1003.001</id></mitre>
  </rule>
</group>

<!-- ===================== LAB: Zeek (network metadata) ===================== -->
<group name="lab_zeek,zeek,network,">
  <rule id="100200" level="0">
    <decoded_as>json</decoded_as>
    <field name="uid">^C\w+</field>
    <field name="id.orig_h">\.</field>
    <description>Zeek: network record</description>
  </rule>
  <rule id="100201" level="3">
    <if_sid>100200</if_sid>
    <field name="name">\w</field>
    <field name="peer">\w</field>
    <description>Zeek weird: $(name) from $(id.orig_h)</description>
  </rule>
  <rule id="100202" level="8">
    <if_sid>100200</if_sid>
    <field name="note">\w</field>
    <description>Zeek notice: $(note) - $(msg)</description>
  </rule>
  <rule id="100203" level="5">
    <if_sid>100200</if_sid>
    <field name="query" type="pcre2">(?i)\.(zip|top|xyz|tk|click|ru)$</field>
    <description>Zeek DNS: lookup of risky TLD $(query) by $(id.orig_h)</description>
    <mitre><id>T1071.004</id></mitre>
  </rule>
  <rule id="100204" level="5">
    <if_sid>100200</if_sid>
    <field name="user_agent" type="pcre2">(?i)^(curl|wget|python-requests|powershell)</field>
    <description>Zeek HTTP: scripted client $(user_agent) -> $(host)$(uri)</description>
    <mitre><id>T1071.001</id></mitre>
  </rule>
</group>
WR
/var/ossec/bin/wazuh-analysisd -t && systemctl restart wazuh-manager && echo RULES-OK
systemctl is-active suricata wazuh-manager
