"""Fetch only b13.pcap from M4-DC-2leaf-ready over the lab Tailscale connection."""
import os
GNS3_HOST = os.environ.get("TVI_GNS3_HOST", "127.0.0.1")
import argparse
import base64
from datetime import datetime, timezone
from getpass import getpass
import hashlib
import http.client
from pathlib import Path
import shutil
import socket
import struct
from tempfile import NamedTemporaryFile

HOST = f"{GNS3_HOST}"
PROJECT = "b15d80fb-c222-436d-96f0-c234f38018eb"
FOLDER = Path(__file__).resolve().parents[1] / "runtime/captures"
MAGIC = {bytes.fromhex(k): v for k, v in (
    ("d4c3b2a1", "<"), ("a1b2c3d4", ">"), ("4d3cb2a1", "<"), ("a1b23c4d", ">"))}


def download():
    user = input(f"GNS3 username ({HOST}): ").strip()
    token = base64.b64encode(f"{user}:{getpass('GNS3 password: ')}".encode()).decode()
    conn = http.client.HTTPConnection(HOST, 80, timeout=45)
    try:
        conn.request("GET", f"/v2/projects/{PROJECT}/files/project-files/captures/b13.pcap",
                     headers={"Authorization": "Basic " + token})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"GNS3 HTTP {response.status} {response.reason}")
        FOLDER.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=FOLDER, delete=False) as f:
            temp = Path(f.name)
            try:
                shutil.copyfileobj(response, f)
                f.flush()
                f.seek(0)
                if f.read(4) not in (*MAGIC, bytes.fromhex("0a0d0d0a")):
                    raise ValueError("Capture missing.")
                dest = FOLDER / "b13.pcap"
                if dest.exists():
                    dest = FOLDER / datetime.now(timezone.utc).strftime("b13-%Y%m%dT%H%M%S_%fZ.pcap")
                temp.rename(dest)
            finally:
                temp.unlink(missing_ok=True)
        return dest
    finally:
        conn.close()


def ipv4(frame, protocol):
    offset = 14
    while frame[offset-2:offset] in (b'\x81\x00', b'\x88\xa8'):
        offset += 4
    packet = frame[offset:]
    if frame[offset-2:offset] != b'\x08\x00' or len(packet) < 20 or packet[0] >> 4 != 4:
        return None
    ihl = (packet[0] & 15) * 4
    if ihl < 20 or packet[9] != protocol or int.from_bytes(packet[6:8], "big") & 0x3fff:
        return None
    return (socket.inet_ntoa(packet[12:16]), socket.inet_ntoa(packet[16:20]),
            packet[ihl:int.from_bytes(packet[2:4], 'big')])


def echo(frame):
    outer = ipv4(frame, 17)
    if not outer:
        return
    src, dst, udp = outer
    if len(udp) < 16 or int.from_bytes(udp[2:4], 'big') != 4789 or not udp[8] & 8:
        return
    if int.from_bytes(udp[12:15], 'big') != 10110:
        return
    inner = ipv4(udp[16:int.from_bytes(udp[4:6], 'big')], 1)
    if not inner or len(inner[2]) < 8 or inner[2][0] not in (0, 8):
        return
    endpoints = {"10.10.200.33": "10.10.204.11", "10.10.200.34": "10.10.204.12"}
    if src != dst and (endpoints.get(src), endpoints.get(dst)) == inner[:2]:
        return src, dst, inner[0], inner[1], inner[2][0]


def inspect(path):
    print("File:", path)
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
        print("SHA256:", digest.hexdigest())
        f.seek(0)
        header = f.read(24)
        order = MAGIC.get(header[:4])
        if not order or len(header) != 24 or struct.unpack_from(order+"I", header, 20)[0] != 1:
            raise ValueError("Saved capture. Only classic Ethernet PCAP is supported.")
        counts = {}
        total = 0
        while record := f.read(16):
            if len(record) != 16:
                raise ValueError("Incomplete record header")
            size = struct.unpack_from(order+"I", record, 8)[0]
            if size > 16777216:
                raise ValueError("Invalid frame size")
            frame = f.read(size)
            if len(frame) != size:
                raise ValueError("Incomplete frame")
            total += 1
            key = echo(frame)
            if key:
                counts[key] = counts.get(key, 0) + 1
        print("Frames:", total)
        if not counts:
            raise ValueError("No matching VTEP and VPCS ICMP pair on VNI 10110.")
        for (a, b, x, y, kind), n in sorted(counts.items()):
            print(a, "->", b, "UDP 4789 VNI 10110", x, "->", y,
                  "echo request" if kind == 8 else "echo reply", n)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, help="Inspect an existing capture offline")
    try:
        inspect(parser.parse_args().file or download())
    except (OSError, http.client.HTTPException, ValueError) as e:
        raise SystemExit(str(e))
