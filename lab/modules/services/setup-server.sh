#!/usr/bin/env bash
# Run as root on the isolated two-node services sample after checking its link.
set -eu
[[ $EUID == 0 && $(hostname -s) == tvi-hq-srv01 ]] || {
    echo "Run as root on tvi-hq-srv01."; exit 1;
}
[[ $(ip -4 -o addr show dev lab0 | awk '{print $4}') == 172.31.250.10/24 ]] || {
    echo "Set the sample address on lab0 first."; exit 1;
}

backup=$(mktemp -d /root/tvi-services-backup.XXXXXXXX)
echo "Backup and rollback directory: $backup"
cd "$backup"
files=(/etc/kea/kea-dhcp4.conf /etc/bind/named.conf.options /etc/bind/named.conf.local)
for file in "${files[@]}"; do cp -a --parents "$file" .; done
zone=/etc/bind/db.lab.tvi.test
if [[ -e $zone ]]; then cp -a --parents "$zone" .; fi

cat > kea.conf <<'EOF'
{
  "Dhcp4": {
    "interfaces-config": { "interfaces": ["lab0"] },
    "lease-database": {
      "type": "memfile", "persist": true
    },
    "valid-lifetime": 3600,
    "subnet4": [{
      "id": 1,
      "subnet": "172.31.250.0/24",
      "pools": [{ "pool": "172.31.250.100 - 172.31.250.150" }],
      "option-data": [
        { "name": "domain-name-servers", "data": "172.31.250.10" },
        { "name": "domain-name", "data": "lab.tvi.test" }
      ]
    }],
    "loggers": [{
      "name": "kea-dhcp4", "severity": "INFO",
      "output_options": [{ "output": "stdout" }]
    }]
  }
}
EOF
cat > options <<'EOF'
options {
    directory "/var/cache/bind";
    listen-on { 127.0.0.1; 172.31.250.10; };
    listen-on-v6 { none; };
    recursion no;
    dnssec-validation no;
    allow-query { 127.0.0.1; 172.31.250.0/24; };
    allow-transfer { none; };
};
EOF
cat > local <<'EOF'
zone "lab.tvi.test" {
    type primary;
    file "/etc/bind/db.lab.tvi.test";
};
EOF
cat > zone <<'EOF'
$TTL 300
@ IN SOA tvi-hq-srv01.lab.tvi.test. hostmaster.lab.tvi.test. (
    2026121001 3600 900 86400 300 )
@            IN NS tvi-hq-srv01.lab.tvi.test.
tvi-hq-srv01 IN A  172.31.250.10
EOF

rollback() {
    for file in "${files[@]}"; do cp -a ".$file" "$file"; done
    if [[ -e .$zone ]]; then cp -a ".$zone" "$zone"; else rm -f "$zone"; fi
    systemctl restart named kea-dhcp4-server
}
# Keep existing package ownership and permissions for existing configuration.
trap 'echo "Setup failed. Restoring from $backup"; rollback' ERR
cat kea.conf > /etc/kea/kea-dhcp4.conf
kea-dhcp4 -t /etc/kea/kea-dhcp4.conf
cat options > /etc/bind/named.conf.options
cat local > /etc/bind/named.conf.local
install -m 0644 zone "$zone"
named-checkzone lab.tvi.test "$zone"
named-checkconf -z /etc/bind/named.conf
systemctl restart named
systemctl restart kea-dhcp4-server
invocation=$(systemctl show -p InvocationID --value kea-dhcp4-server)
for attempt in {1..10}; do
    if journalctl "_SYSTEMD_INVOCATION_ID=$invocation" -o cat --no-pager | grep -F 'DHCP4_STARTED'; then
        break
    fi
    if ! systemctl is-active --quiet kea-dhcp4-server || [[ $attempt == 10 ]]; then
        journalctl "_SYSTEMD_INVOCATION_ID=$invocation" -n 20 --no-pager
        echo "Kea startup could not be confirmed."
        false
    fi
    sleep 1
done
systemctl is-active named
systemctl is-active kea-dhcp4-server
trap - ERR
