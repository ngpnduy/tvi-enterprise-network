#!/bin/sh
# Dedicated management TAP and bridge; intentionally no IPv4/IPv6 allocation.
set -eu
ip link show tvi-mgmt0 >/dev/null 2>&1 || ip link add name tvi-mgmt0 type bridge
ip link show tvi-mgmt-tap >/dev/null 2>&1 || ip tuntap add dev tvi-mgmt-tap mode tap user tvi-gns3
ip link set dev tvi-mgmt-tap master tvi-mgmt0
ip link set dev tvi-mgmt-tap up
ip link set dev tvi-mgmt0 up
