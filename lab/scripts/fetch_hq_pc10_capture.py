"""Save the PC10 access-link capture from the N2-dev GNS3 controller."""
import base64
import json
import shutil
import sys
from getpass import getpass
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile
from urllib.parse import quote
from urllib.request import Request, urlopen

API = "http://100.119.42.5/v2"
TARGET = {"TVI-HQ-PC10", "TVI-HQ-ACC01"}


def main():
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
    link, = [link for link in get_json(root + "/links")
             if {names[n["node_id"]] for n in link["nodes"]} == TARGET]
    path = root + "/links/" + link["link_id"]
    link = get_json(path)
    filename = link.get("capture_file_path") or link.get("capture_file_name")
    if link["capturing"]:
        with request(path + "/stop_capture", b"{}"):
            pass
        link = get_json(path)
        if link["capturing"]:
            sys.exit("Capture is still running on the PC10 link.")
    filename = filename or link.get("capture_file_path") or link.get("capture_file_name")
    if not filename:
        sys.exit("Controller returned no capture filename for PC10.")
    name = PurePosixPath(filename).name
    print("N2-dev / TVI-HQ-PC10 <-> TVI-HQ-ACC01:", name)
    dest = Path(__file__).resolve().parents[1] / "runtime/captures/hq-pc10-dns.pcap"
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
