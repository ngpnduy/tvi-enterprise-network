#!/usr/bin/env bash
# B16.1, Ubuntu console only. Leave HA activation to install.sh apply.
set -euo pipefail
fail() { echo "STOP: $*" >&2; exit 1; }
[[ $EUID == 0 && $(hostname -s) == tvi-hq-srv02 ]] || fail "Run with sudo on tvi-hq-srv02 only"
cd "$(dirname "$(readlink -f "$0")")"
ip link show lab0 >/dev/null || fail "No lab0"
[[ ! -e /var/lib/kea/.tvi-n4 && ! -e /etc/kea/tvi-ha.pass ]] || fail "N4 already installed"
file=etc/netplan/90-tvi-hq-srv02.yaml
[[ -s $file ]] || fail "Incomplete bundle"
if [[ -e /$file ]]; then
    cmp -s "$file" "/$file" || fail "Existing /$file differs"
fi
if ip -4 -o addr show dev lab0 | awk '$4 != "10.10.2.12/25" { other=1 } END { exit !other }'; then
    fail "Unexpected IPv4 on lab0"
fi
if ip -4 route show default | grep -v '^default via 10.10.2.1 dev lab0 ' | grep -q .; then
    fail "Unexpected IPv4 default"
fi
case ${1:-iso} in
    iso)
        media=/mnt/tvi-media
        mkdir -p "$media"
        if ! mountpoint -q "$media"; then
            mount -o ro /dev/sr0 "$media" || fail "Check SRV02 offline ISO or use --local"
        fi
        repo=$media/offline-repo
        ;;
    --local)
        # Only use a copy from the team's authenticated SRV01 console.
        repo=/var/local/tvi-offline-repo
        [[ $(stat -c %u "$repo") == 0 && ! -L $repo ]] || fail "Expected root-owned $repo"
        ;;
    *) fail "Usage: prepare-srv02.sh [--local]" ;;
esac
[[ -s $repo/Packages ]] || fail "Missing $repo/Packages. Copy offline-repo from SRV01 and use --local."
for pkg in kea-dhcp4-server bind9 chrony; do
    grep -Fxq "Package: $pkg" "$repo/Packages" || fail "Missing $pkg in $repo"
done
list=$(mktemp --suffix=.list)
trap 'rm -f "$list"' EXIT
echo "deb [trusted=yes] file:$repo ./" > "$list"
apt=(apt-get -o Dir::Etc::sourcelist="$list" -o Dir::Etc::sourceparts=- -o Acquire::Languages=none)
export DEBIAN_FRONTEND=noninteractive
"${apt[@]}" update
"${apt[@]}" install -y --no-install-recommends kea-dhcp4-server bind9 chrony rsyslog dnsutils openssh-server
systemctl stop kea-dhcp4-server
dpkg-query -W kea-dhcp4-server bind9 chrony rsyslog openssh-server
command -v nft
if [[ ! -e /$file ]]; then
    install -m 600 "$file" "/$file"
    if ! netplan generate || ! netplan apply; then
        rm -f "/$file"
        netplan apply || true
        fail "Netplan failed, removed new overlay"
    fi
else
    netplan generate && netplan apply || fail "Netplan failed"
fi
ip -br address show lab0
ip route
ip -6 route show default
ip -4 -o addr show dev lab0 | grep -q ' 10.10.2.12/25 ' || fail "Check IPv4"
ip -6 -o addr show dev lab0 | grep -q ' 2001:db8:10:70::12/64 ' || fail "Check IPv6"
ping -c 3 -W 2 10.10.2.1
ping -c 3 -W 2 10.10.2.11
systemctl is-active --quiet ssh.socket || systemctl is-active ssh
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
echo SRV02_BASE_READY
