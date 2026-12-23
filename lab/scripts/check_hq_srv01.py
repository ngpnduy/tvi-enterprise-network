"""Inspect the integrated HQ server before boot; optionally set its seed NIC MAC."""
import os
GNS3_HOST = os.environ.get("TVI_GNS3_HOST", "127.0.0.1")
import argparse
import base64
from getpass import getpass
import json
import sys
from urllib.error import URLError
from urllib.request import Request, urlopen

API = f"http://{GNS3_HOST}/v2"
MAC = "52:54:00:12:34:00"
ISO = "TVI-HQ-SRV01-offline-seed.iso"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--set-mac", action="store_true")
    args = parser.parse_args()
    user = input("GNS3 API username: ").strip()
    token = base64.b64encode(f"{user}:{getpass('GNS3 API password: ')}".encode()).decode()

    def api(path, data=None):
        req = Request(API + path, headers={"Authorization": "Basic " + token, "Content-Type": "application/json"},
                      method="GET" if data is None else "PUT",
                      data=None if data is None else json.dumps(data).encode())
        with urlopen(req, timeout=15) as response:
            return json.loads(response.read() or b"null")

    project, = [p for p in api("/projects") if p["name"] == "N2-dev"]
    nodes = f"/projects/{project['project_id']}/nodes"
    node, = [n for n in api(nodes) if n["name"] == "TVI-HQ-SRV01"]
    path = f"{nodes}/{node['node_id']}"
    node = api(path)
    props = node["properties"]
    print("N2-dev / TVI-HQ-SRV01:", node["status"], "adapters:", props.get("adapters"),
          "MAC:", props.get("mac_address"), "CD/DVD:", props.get("cdrom_image"))
    if (node["node_type"] != "qemu" or node["status"] != "stopped" or
            props.get("adapters") != 1 or props.get("cdrom_image") != ISO):
        sys.exit("Check the node state, adapter count and seed ISO in the UI.")
    if str(props.get("mac_address")).lower() != MAC:
        if not args.set_mac:
            sys.exit("MAC differs. Run with --set-mac to apply the seed MAC.")
        api(path, {"properties": {"mac_address": MAC}})
    verified = api(path)["properties"]
    if (str(verified.get("mac_address")).lower() != MAC or verified.get("adapters") != 1
            or verified.get("cdrom_image") != ISO):
        sys.exit("Settings readback did not match.")
    print("Verified: Ethernet 0,", MAC + ",", ISO)


if __name__ == "__main__":
    try:
        main()
    except (URLError, TimeoutError, ValueError, KeyError) as exc:
        sys.exit(f"Preflight failed ({exc}). Check API access and the exact project/node names.")
