#!/usr/bin/env bash
# Cai cau hinh dich vu cho tvi-hq-srv02. Chay bang root, tu thu muc chua file nay.
#   ./install.sh secrets   (chi SRV01) tao khoa dung chung, roi chep sang SRV02
#   ./install.sh apply     sao luu, kiem tra cu phap, cai va khoi dong lai
set -euo pipefail
S=/root/tvi-n4-secrets
[[ $EUID == 0 && $(hostname -s) == tvi-hq-srv02 ]] || { echo "Can chay bang root tren tvi-hq-srv02."; exit 1; }
cd "$(dirname "$(readlink -f "$0")")"
case "${1:-}" in
secrets)
    [[ tvi-hq-srv02 == tvi-hq-srv01 ]] || { echo "Tao khoa tren SRV01 roi chep sang."; exit 1; }
    [[ ! -e $S/kea-ha.pass ]] || { echo "$S da co khoa; khong ghi de."; exit 1; }
    install -d -m 700 $S
    (umask 077; od -An -N24 -tx1 /dev/urandom | tr -d ' \n' > $S/kea-ha.pass; tsig-keygen tvi-xfer > $S/tvi-xfer.key)
    echo "Da tao $S. Chep ca thu muc sang SRV02 (quyen 700), khong dua vao Git."
    exit ;;
apply) ;;
*) sed -n 2,4p "$0"; exit 1 ;;
esac
[[ -s $S/kea-ha.pass && -s $S/tvi-xfer.key ]] || { echo "Thieu khoa trong $S."; exit 1; }
for c in kea-dhcp4 named chronyd rsyslogd nft; do command -v $c >/dev/null || { echo "Chua cai $c."; exit 1; }; done
ip -4 -o addr show dev lab0 | grep -q ' 10.10.2.12/' || echo "Luu y: lab0 chua co 10.10.2.12; chay 'netplan apply' sau khi cai."

B=$(mktemp -d /root/tvi-n4-backup.XXXXXX); echo "Sao luu: $B"
mapfile -t F < <(find etc -type f)
PUBLIC=("${F[@]}")
for f in "${F[@]}"; do [[ ! -e /$f ]] || cp -a --parents "/$f" "$B"; done
for f in etc/kea/tvi-ha.pass etc/bind/tvi-xfer.key; do
    F+=("$f")
    [[ ! -e /$f ]] || cp -a --parents "/$f" "$B"
done
restore() {
    echo "LOI - khoi phuc tu $B"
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
install -d -m 750 -o _kea -g _kea /var/lib/kea   # chua co neu Kea chua chay lan nao
for f in "${PUBLIC[@]}"; do install -D -m 644 "$f" "/$f"; done
chmod 600 /etc/netplan/90-tvi-hq-srv02.yaml
install -m 640 -g "$(id -gn _kea)" $S/kea-ha.pass /etc/kea/tvi-ha.pass
install -m 640 -g bind $S/tvi-xfer.key /etc/bind/tvi-xfer.key
kea-dhcp4 -t /etc/kea/kea-dhcp4.conf >/dev/null
named-checkconf -z >/dev/null
rsyslogd -N1 2>/dev/null
nft -c -f /etc/nftables.conf
# Subnet ID doi theo quy uoc <octet><VLAN>; lease cu mang ID cu nen phai lam lai tu dau (ban cu o $B).
# kea-lfc gop cac file kea-leases4.csv.* luc khoi dong nen phai don ca chung.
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
echo "XONG. Backup: $B. Review files and active leases before manual rollback."
