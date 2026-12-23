#!/bin/sh
set -eu
REPO=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
test -f /etc/tvi-gns3/server.conf
test -f /var/lib/tailscale/tailscaled.state
install -m 0644 "$REPO/lab/gns3/templates/gns3-wsl-access.nft" /etc/tvi-gns3/access.nft
nft --check -f /etc/tvi-gns3/access.nft
cat > /etc/systemd/system/tvi-gns3-access.service <<'UNIT'
[Unit]
Description=TVI GNS3 input filter, private tailnet and local access
After=network-pre.target
Before=tailscaled.service tvi-gns3.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/sbin/nft -f /etc/tvi-gns3/access.nft
ExecReload=/usr/sbin/nft -f /etc/tvi-gns3/access.nft

[Install]
WantedBy=multi-user.target
UNIT
install -d /etc/systemd/system/tailscaled.service.d
cat > /etc/systemd/system/tailscaled.service.d/tvi-access.conf <<'UNIT'
[Unit]
Requires=tvi-gns3-access.service
After=tvi-gns3-access.service
UNIT
systemctl daemon-reload
systemctl enable tvi-gns3-access.service tvi-gns3-management.service tvi-gns3.service tailscaled.service
systemctl start tvi-gns3-access.service tailscaled.service tvi-gns3-management.service tvi-gns3.service
tailscale ip -4
systemctl is-active tvi-gns3-access.service tvi-gns3-management.service tvi-gns3.service tailscaled.service
