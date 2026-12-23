#!/usr/bin/env bash
# Run as root from this directory on tvi-hq-srv01.
#   ./install.sh secrets   generate keys on SRV01 and transfer privately to SRV02
#   ./install.sh apply     back up, validate, install and restart
set -euo pipefail
S=/root/tvi-n4-secrets
[[ $EUID == 0 && $(hostname -s) == tvi-hq-srv01 ]] || { echo "Run as root on tvi-hq-srv01."; exit 1; }
cd "$(dirname "$(readlink -f "$0")")"
case "${1:-}" in
secrets)
    [[ tvi-hq-srv01 == tvi-hq-srv01 ]] || { echo "Copy the keys from SRV01."; exit 1; }
    [[ ! -e $S/kea-ha.pass ]] || { echo "$S already contains keys. Refusing overwrite."; exit 1; }
    install -d -m 700 $S
    (umask 077; od -An -N24 -tx1 /dev/urandom | tr -d ' \n' > $S/kea-ha.pass; tsig-keygen tvi-xfer > $S/tvi-xfer.key)
    echo "Copy $S to SRV02 with mode 700. Keep keys outside Git."
    exit ;;
apply) ;;
*) sed -n 2,4p "$0"; exit 1 ;;
esac
[[ -s $S/kea-ha.pass && -s $S/tvi-xfer.key ]] || { echo "Missing keys in $S."; exit 1; }
for c in kea-dhcp4 named chronyd rsyslogd nft; do command -v $c >/dev/null || { echo "Missing dependency $c."; exit 1; }; done
ip -4 -o addr show dev lab0 | grep -q ' 10.10.2.11/' || echo "lab0 lacks 10.10.2.11. Review netplan before applying."

B=$(mktemp -d /root/tvi-n4-backup.XXXXXX); echo "Backup: $B"
mapfile -t F < <(find etc -type f)
PUBLIC=("${F[@]}")
for f in "${F[@]}"; do [[ ! -e /$f ]] || cp -a --parents "/$f" "$B"; done
for f in etc/kea/tvi-ha.pass etc/bind/tvi-xfer.key; do
    F+=("$f")
    [[ ! -e /$f ]] || cp -a --parents "/$f" "$B"
done
restore() {
    echo "Error. Restoring from $B"
    for f in "${F[@]}"; do if [[ -e $B/$f ]]; then cp -a "$B/$f" "/$f"; else rm -f "/$f"; fi; done
    if [[ -f $B/reset-started ]]; then
        systemctl stop kea-dhcp4-server
        rm -f /var/lib/kea/kea-leases4.csv /var/lib/kea/kea-leases4.csv.* /var/lib/kea/.tvi-n4
        cp -a "$B/leases/." /var/lib/kea/
    fi
    # nft applies its ruleset atomically. Do not remove a previous table on failure.
    systemctl restart kea-dhcp4-server named chrony rsyslog || true
}
trap restore ERR
install -d -m 750 -o _kea -g _kea /var/lib/kea   # ensure the Kea state directory exists
for f in "${PUBLIC[@]}"; do install -D -m 644 "$f" "/$f"; done
chmod 600 /etc/netplan/90-tvi-hq-srv01.yaml
install -m 640 -g "$(id -gn _kea)" $S/kea-ha.pass /etc/kea/tvi-ha.pass
install -m 640 -g bind $S/tvi-xfer.key /etc/bind/tvi-xfer.key
kea-dhcp4 -t /etc/kea/kea-dhcp4.conf >/dev/null
named-checkconf -z >/dev/null
rsyslogd -N1 2>/dev/null
nft -c -f /etc/nftables.conf
# Reset legacy leases on first install after backing up to $B.
# Remove fragments that kea-lfc would merge on startup.
if [[ ! -e /var/lib/kea/.tvi-n4 ]]; then
    mkdir -m 700 "$B/leases"
    systemctl stop kea-dhcp4-server
    for f in /var/lib/kea/kea-leases4.csv /var/lib/kea/kea-leases4.csv.*; do
        [[ ! -e $f ]] || cp -a "$f" "$B/leases/"
    done
    touch "$B/reset-started"
    rm -f /var/lib/kea/kea-leases4.csv /var/lib/kea/kea-leases4.csv.*
    touch /var/lib/kea/.tvi-n4
fi
systemctl restart named chrony rsyslog kea-dhcp4-server
sleep 3
for svc in named chrony rsyslog kea-dhcp4-server; do systemctl is-active "$svc"; done
nft -f /etc/nftables.conf
systemctl enable nftables named chrony rsyslog kea-dhcp4-server >/dev/null 2>&1 || true
trap - ERR
echo "Done. Backup: $B. Review files and active leases before manual rollback."
