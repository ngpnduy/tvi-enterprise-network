"""Save the PC10 access-link or HQ uplink capture from the N2-dev GNS3 controller."""
import os
GNS3_HOST = os.environ.get("TVI_GNS3_HOST", "127.0.0.1")
import argparse
import base64
from datetime import datetime, timezone
from stop_hq_uplink_capture import ENDPOINTS
import json
import shutil
import sys
from getpass import getpass
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile
from urllib.parse import quote
from urllib.request import Request, urlopen

API = f"http://{GNS3_HOST}/v2"
TARGET = {"TVI-HQ-PC10", "TVI-HQ-ACC01"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pc10-ipv6", action="store_true",
                      help="Stop and download the active PC10 access capture to a new IPv6 file")
    mode.add_argument("--hq-uplink", action="store_true",
                        help="Stop and download the active ACC01 Gi0/0 to DIST01 Gi0/3 capture")
    args = parser.parse_args()
    label = "TVI-HQ-ACC01 Gi0/0 <-> TVI-HQ-DIST01 Gi0/3" if args.hq_uplink else "TVI-HQ-PC10 <-> TVI-HQ-ACC01"
    username = input("GNS3 API username: ").strip()
    password = getpass("GNS3 API password: ")
    token = base64.b64encode(f"{username}:{password}".encode()).decode()

    def request(path, data=None):
        headers = {"Authorization": "Basic " + token, "Content-Type": "application/json"}
        return urlopen(Request(API + path, data=data, headers=headers), timeout=30)

    def get_json(path):
        with request(path) as response:
            return json.load(response)

    project, = [p for p in get_json("/projects") if p["name"] == "N2-dev"]
    root = "/projects/" + project["project_id"]
    names = {n["node_id"]: n["name"] for n in get_json(root + "/nodes")}
    def matches(link):
        if args.hq_uplink:
            return {(names[n["node_id"]], n["adapter_number"], n["port_number"])
                    for n in link["nodes"]} == ENDPOINTS
        return {names[n["node_id"]] for n in link["nodes"]} == TARGET

    link, = [item for item in get_json(root + "/links") if matches(item)]
    path = root + "/links/" + link["link_id"]
    link = get_json(path)
    if not matches(link) or ((args.hq_uplink or args.pc10_ipv6) and not link["capturing"]):
        sys.exit("Target changed or no active capture. No stop request sent.")
    filename = link.get("capture_file_path") or link.get("capture_file_name")
    if link["capturing"]:
        with request(path + "/stop_capture", b"{}"):
            pass
        link = get_json(path)
        if link["capturing"]:
            sys.exit("Capture is still running on the selected link.")
    filename = filename or link.get("capture_file_path") or link.get("capture_file_name")
    if not filename:
        sys.exit("Controller returned no capture filename for the selected link.")
    name = PurePosixPath(filename).name
    print("N2-dev /", label, name)
    dest = Path(__file__).resolve().parents[1] / "runtime/captures/hq-pc10-dns.pcap"
    if args.hq_uplink or args.pc10_ipv6:
        location = "uplink" if args.hq_uplink else "pc10"
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
        dest = dest.with_name(f"hq-ipv6-{location}-{stamp}.pcap")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with request(root + "/files/project-files/captures/" + quote(name, safe="")) as response:
        with NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
            temp = Path(tmp.name)
            try:
                shutil.copyfileobj(response, tmp)
                tmp.flush()
                with temp.open("rb") as capture:
                    magic = capture.read(4).hex()
                if magic not in {"d4c3b2a1", "a1b2c3d4", "4d3cb2a1", "a1b23c4d", "0a0d0d0a"}:
                    sys.exit("Downloaded file has no recognized capture header.")
                temp.replace(dest)
            finally:
                temp.unlink(missing_ok=True)
    print("Saved:", dest)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(f"Could not fetch PC10 capture: {exc}")
