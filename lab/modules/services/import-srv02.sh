#!/usr/bin/env bash
# Input is a private staging directory received over authenticated SSH from SRV01.
set -euo pipefail
[[ $EUID == 0 && $(hostname -s) == tvi-hq-srv02 ]] || exit 1
cd "$(dirname "$(readlink -f "$0")")"
src=/home/labadmin/tvi-incoming
repo=/var/local/tvi-offline-repo
keys=/root/tvi-n4-secrets
[[ -f $src/READY && -s $src/offline-repo/Packages ]] || { echo "Incomplete transfer"; exit 1; }
[[ ! -e $keys && ! -L $keys && ! -L $repo ]] || { echo "Check existing destination"; exit 1; }
shopt -s nullglob
packages=("$src"/offline-repo/*.deb)
[[ ${#packages[@]} == 131 ]] || { echo "Expected 131 deb files"; exit 1; }
for file in "${packages[@]}" "$src/offline-repo/Packages" "$src/kea-ha.pass" "$src/tvi-xfer.key"; do
    [[ -f $file && -s $file && ! -L $file ]] || { echo "Invalid input file"; exit 1; }
done
install -d -m 755 "$repo"
install -m 644 "${packages[@]}" "$src/offline-repo/Packages" "$repo/"
bash ./prepare-srv02.sh --local
mkdir -m 700 "$keys"
install -m 600 "$src/kea-ha.pass" "$src/tvi-xfer.key" "$keys/"
cmp -s "$src/kea-ha.pass" "$keys/kea-ha.pass"
cmp -s "$src/tvi-xfer.key" "$keys/tvi-xfer.key"
rm "$src/kea-ha.pass" "$src/tvi-xfer.key"
echo SRV02_KEYS_READY
