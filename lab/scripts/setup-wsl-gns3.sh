#!/bin/sh
# Run as root in the existing Ubuntu WSL2 distribution. No Windows boot changes.
set -eu
SCRIPT_DIR=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
BASE=/opt/tvi-gns3
DATA=/var/lib/tvi-gns3
getent passwd tvi-gns3 >/dev/null || useradd --system --create-home --home-dir "$DATA" --shell /usr/sbin/nologin tvi-gns3
usermod -aG kvm tvi-gns3
install -d -m 0755 "$BASE/bin" "$BASE/src" /etc/tvi-gns3
if [ ! -e /etc/tvi-gns3/gns3_controller.conf ]; then
  printf '{}\n' > /etc/tvi-gns3/gns3_controller.conf
  chown tvi-gns3:tvi-gns3 /etc/tvi-gns3/gns3_controller.conf
  chmod 0640 /etc/tvi-gns3/gns3_controller.conf
fi
install -d -o tvi-gns3 -g tvi-gns3 "$DATA/projects" "$DATA/images/QEMU" "$DATA/appliances" "$DATA/symbols"
if [ ! -x "$BASE/venv/bin/python" ]; then python3 -m venv "$BASE/venv"; fi
"$BASE/venv/bin/python" -m pip install --disable-pip-version-check 'gns3-server==2.2.61'
if [ ! -x "$BASE/bin/ubridge" ]; then
  curl --fail --location --retry 3 https://github.com/GNS3/ubridge/archive/refs/tags/v1.3.3.tar.gz -o "$BASE/src/ubridge-v1.3.3.tar.gz"
  tar -xzf "$BASE/src/ubridge-v1.3.3.tar.gz" -C "$BASE/src"
  make -C "$BASE/src/ubridge-1.3.3" -j2
  install -m 0750 -o root -g tvi-gns3 "$BASE/src/ubridge-1.3.3/ubridge" "$BASE/bin/ubridge"
  setcap cap_net_admin,cap_net_raw=ep "$BASE/bin/ubridge"
fi
install -m 0755 "$SCRIPT_DIR/management-bridge.sh" "$BASE/bin/management-bridge.sh"
cat > /etc/systemd/system/tvi-gns3.service <<'UNIT'
[Unit]
Description=TVI GNS3 2.2.61 on WSL2 KVM
After=network-online.target tailscaled.service tvi-gns3-management.service tvi-gns3-access.service
Requires=tvi-gns3-access.service
Wants=network-online.target tvi-gns3-management.service

[Service]
Type=simple
User=tvi-gns3
Group=tvi-gns3
SupplementaryGroups=kvm
WorkingDirectory=/var/lib/tvi-gns3
Environment=HOME=/var/lib/tvi-gns3
ExecStart=/opt/tvi-gns3/venv/bin/gns3server --config /etc/tvi-gns3/server.conf
Restart=on-failure
RestartSec=3
TimeoutStopSec=45
CPUQuota=400%
MemoryMax=4G
MemorySwapMax=1G
AmbientCapabilities=CAP_NET_BIND_SERVICE
UMask=0077

[Install]
WantedBy=multi-user.target
UNIT
cat > /etc/systemd/system/tvi-gns3-management.service <<'UNIT'
[Unit]
Description=Isolated TVI management bridge (no lab IP assigned)
After=network.target
Before=tvi-gns3.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/sh /opt/tvi-gns3/bin/management-bridge.sh
# Keep the bridge during a GNS3 service restart. Do not attach any physical NIC.

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
"$BASE/venv/bin/gns3server" --version
qemu-system-x86_64 --version | head -1
sha256sum "$BASE/src/ubridge-v1.3.3.tar.gz" "$BASE/bin/ubridge"
getcap "$BASE/bin/ubridge"
id tvi-gns3
echo 'Software prepared. API config, firewall and tailnet migration must precede startup.'
