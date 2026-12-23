"""Stop the GNS3 controller capture for the N2-dev HQ ACC01-DIST01 uplink."""
import os
GNS3_HOST = os.environ.get("TVI_GNS3_HOST", "127.0.0.1")
import base64
from getpass import getpass
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API = f"http://{GNS3_HOST}/v2"
ENDPOINTS = {("TVI-HQ-DIST01", 3, 0), ("TVI-HQ-ACC01", 0, 0)}


def main():
    username = input("GNS3 API username: ").strip()
    password = getpass("GNS3 API password: ")
    token = base64.b64encode(f"{username}:{password}".encode()).decode()

    def api(path, stop=False):
        req = Request(API + path, data=b"{}" if stop else None,
                      headers={"Authorization": "Basic " + token, "Content-Type": "application/json"})
        with urlopen(req, timeout=15) as response:
            return json.loads(response.read() or b"null")

    project, = [p for p in api("/projects") if p["name"] == "N2-dev"]
    root = "/projects/" + project["project_id"]
    names = {n["node_id"]: n["name"] for n in api(root + "/nodes")}
    matches = []
    for link in api(root + "/links"):
        ends = {(names[n["node_id"]], n["adapter_number"], n["port_number"]) for n in link["nodes"]}
        if ends == ENDPOINTS:
            matches.append(link)
    if len(matches) != 1:
        sys.exit("Could not uniquely identify the HQ uplink; no stop request sent.")
    path = root + "/links/" + matches[0]["link_id"]
    before = api(path)
    print("Target: N2-dev / TVI-HQ-DIST01 Gi0/3 <-> TVI-HQ-ACC01 Gi0/0")
    print("Controller before:", before["capturing"], "| Capture file:", before.get("capture_file_path"))
    api(path + "/stop_capture", stop=True)
    after = api(path)
    print("Controller after:", after["capturing"])
    if after["capturing"] is not False:
        sys.exit("Controller still reports an active capture.")
    if before["capturing"] is False:
        print("Controller was already inactive. Adapter-level state is unverified.")


if __name__ == "__main__":
    try:
        main()
    except HTTPError as exc:
        sys.exit(f"GNS3 HTTP {exc.code}: {exc.read(1024).decode(errors='replace')}")
    except (URLError, TimeoutError, KeyError, ValueError) as exc:
        sys.exit(f"Could not verify the capture state: {exc}")
