f=/var/ossec/etc/local_internal_options.conf
grep -q decoder_order_size $f || echo "analysisd.decoder_order_size=1024" >> $f
systemctl restart wazuh-manager
systemctl is-active wazuh-manager
sleep 60
/var/ossec/bin/agent_control -l | grep 001
echo "json errors in last 200 log lines: $(tail -200 /var/ossec/logs/ossec.log | grep -c 'Too many fields')"
