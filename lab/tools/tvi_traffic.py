#!/usr/bin/env python3
"""Phát và đo tải cho T10. Chỉ cần Python 3, không cần gói ngoài.

Máy nhận:  python3 tvi_traffic.py recv
Máy gửi:   python3 tvi_traffic.py send <IP máy nhận> --seconds 30 [--no-bulk]

Gửi đồng thời: voice (3 cuộc gọi 50 gói/s, UDP 16384-16386), video (~0,6 Mbps,
UDP 5004) và bulk (~3 Mbps, UDP 5201). DSCP do EDGE đánh dấu theo cổng/VLAN nguồn.
Máy nhận in tỉ lệ mất gói, jitter (RFC 3550) và độ trễ tăng thêm so với gói nhanh nhất
của luồng đó; không cần hai máy đồng bộ giờ.
"""
import argparse
import json
import select
import socket
import struct
import threading
import time

HEAD = struct.Struct("!4sIIQ")   # magic, run id, số thứ tự, thời điểm gửi (ns)
PORTS = {16384: "voice", 16385: "voice", 16386: "voice", 5004: "video", 5201: "bulk"}
PLAN = {16384: (50, 160), 16385: (50, 160), 16386: (50, 160), 5004: (62, 1200), 5201: (312, 1200)}
TOTAL = 0xFFFFFFFF               # gói kết thúc: trường thời gian mang tổng số gói đã gửi


def family(host):
    return socket.AF_INET6 if ":" in host else socket.AF_INET


def send(args):
    run = int(time.time()) & 0xFFFFFFFF
    start = time.monotonic() + 0.5

    def flow(port):
        rate, size = PLAN[port]
        sock = socket.socket(family(args.host), socket.SOCK_DGRAM)
        pad, count = b"x" * (size - HEAD.size), args.seconds * rate
        for seq in range(count):
            time.sleep(max(0, start + seq / rate - time.monotonic()))
            sock.sendto(HEAD.pack(b"TVI1", run, seq, time.time_ns()) + pad, (args.host, port))
        time.sleep(2)
        for _ in range(5):
            sock.sendto(HEAD.pack(b"TVI1", run, TOTAL, count), (args.host, port))
            time.sleep(0.2)

    threads = [threading.Thread(target=flow, args=(p,)) for p in PLAN if not (args.no_bulk and p == 5201)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(f"Đã gửi xong lượt {run}; xem kết quả ở máy nhận.")


def report(port, f):
    lost = f["total"] - len(f["seen"])
    base = min(f["delay"])
    extra = sorted((x - base) / 1e6 for x in f["delay"])
    return {"flow": PORTS[port], "port": port, "sent": f["total"], "received": len(f["seen"]),
            "loss_pct": round(100 * lost / f["total"], 2), "jitter_ms": round(f["jitter"] / 1e6, 2),
            "extra_delay_avg_ms": round(sum(extra) / len(extra), 1),
            "extra_delay_p95_ms": round(extra[int(0.95 * (len(extra) - 1))], 1)}


def recv(args):
    socks = {}
    for port in PORTS:
        try:
            s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
            s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
            s.bind(("::", port))
        except OSError:          # máy không bật IPv6
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.bind(("0.0.0.0", port))
        socks[s] = port
    flows, finished = {}, set()
    print("Đang chờ; Ctrl+C để dừng.", flush=True)
    while True:
        for s in select.select(list(socks), [], [])[0]:
            data = s.recv(2048)
            now = time.time_ns()
            if len(data) < HEAD.size:
                continue
            magic, run, seq, stamp = HEAD.unpack_from(data)
            key = (run, socks[s])
            if magic != b"TVI1" or key in finished:
                continue
            f = flows.setdefault(key, {"seen": set(), "delay": [], "jitter": 0.0, "last": None})
            if seq == TOTAL:
                finished.add(key)
                f["total"] = stamp
                row = report(key[1], f) if f["delay"] else {"flow": PORTS[key[1]], "port": key[1], "sent": stamp, "received": 0, "loss_pct": 100.0}
                print(json.dumps({"run": run, "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **row}), flush=True)
                del flows[key]
            elif seq not in f["seen"]:
                f["seen"].add(seq)
                delay = now - stamp
                if f["last"] is not None:
                    f["jitter"] += (abs(delay - f["last"]) - f["jitter"]) / 16
                f["last"] = delay
                f["delay"].append(delay)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("recv")
    p = sub.add_parser("send")
    p.add_argument("host")
    p.add_argument("--seconds", type=int, default=30)
    p.add_argument("--no-bulk", action="store_true")
    a = ap.parse_args()
    try:
        {"send": send, "recv": recv}[a.cmd](a)
    except KeyboardInterrupt:
        pass
