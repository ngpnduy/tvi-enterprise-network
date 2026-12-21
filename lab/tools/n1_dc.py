#!/usr/bin/env python3
"""Người 1: dựng và kiểm thử underlay OSPF DC + biên HQ–DC trên project GNS3 riêng.

    python3 lab/tools/n1_dc.py build     # tạo project N1-DC-underlay: 4 IOSv + 1 IOSvL2, nối dây theo link-map
    python3 lab/tools/n1_dc.py run       # bật, nạp cấu hình, kiểm thử, ghi evidence
    python3 lab/tools/n1_dc.py stop      # tắt mọi node của project
    python3 lab/tools/n1_dc.py projects  # project nào đang mở, giữ bao nhiêu cổng console
    python3 lab/tools/n1_dc.py close "TÊN"   # đóng một project mà mọi node đều đã tắt

Không đụng N2-dev. Cần khoảng 4 GiB RAM trên host: tắt các project khác trước.
Mật khẩu GNS3 hỏi lúc chạy, không lưu.
"""
import argparse
import re
import socket
import sys
import time
from datetime import datetime
from getpass import getpass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import n4_lab as lab  # noqa: E402

ROOT = lab.ROOT
PROJECT = "N1-DC-underlay"
CFG = ROOT / "configurations/dc-underlay-iosv"
ROUTERS = ["TVI-HQ-SPINE01", "TVI-HQ-SPINE02", "TVI-HQ-LEAF01", "TVI-HQ-LEAF02"]
STUB = "TVI-HQ-DIST01-STUB"
POS = {"TVI-HQ-SPINE01": (-150, -150), "TVI-HQ-SPINE02": (150, -150), "TVI-HQ-LEAF01": (-150, 50),
       "TVI-HQ-LEAF02": (150, 50), STUB: (-150, 250)}
# Cảnh báo/thông báo của IOS, không phải lỗi: "% Warning: use /31 mask...",
# "% OSPF: Reference bandwidth is changed...", "% Interface ... removed due to enabling VRF".
CLI_ERROR = re.compile(r"^(%(?! ?Warning)(?! ?\w+-\d-)(?! ?OSPF: Reference bandwidth)(?!.*removed due to enabling VRF).*|Hardware failure.*|.*Invalid input detected.*)$", re.M)
RID = {"TVI-HQ-SPINE01": "10.10.200.1", "TVI-HQ-SPINE02": "10.10.200.2",
       "TVI-HQ-LEAF01": "10.10.200.3", "TVI-HQ-LEAF02": "10.10.200.4"}
PEERS = {"TVI-HQ-SPINE01": ("TVI-HQ-LEAF01", "TVI-HQ-LEAF02"), "TVI-HQ-SPINE02": ("TVI-HQ-LEAF01", "TVI-HQ-LEAF02"),
         "TVI-HQ-LEAF01": ("TVI-HQ-SPINE01", "TVI-HQ-SPINE02"), "TVI-HQ-LEAF02": ("TVI-HQ-SPINE01", "TVI-HQ-SPINE02")}


class Gns3(lab.Gns3):
    """Như n4_lab nhưng tạo project nếu chưa có."""

    def __init__(self, create=False):
        user = input(f"GNS3 API username ({lab.HOST}): ").strip()
        import base64
        token = base64.b64encode(f"{user}:{getpass('GNS3 API password: ')}".encode()).decode()
        self.headers = {"Authorization": "Basic " + token, "Content-Type": "application/json"}
        found = [p for p in self.call("/projects") if p["name"] == PROJECT]
        if not found:
            if not create:
                sys.exit(f"Chưa có project {PROJECT}; chạy build trước.")
            found = [self.call("/projects", {"name": PROJECT})]
            print("đã tạo project", PROJECT)
        self.pid = found[0]["project_id"]
        self.path = f"/projects/{self.pid}"
        if found[0].get("status") != "opened":
            self.call(self.path + "/open", {})
        self.refresh()

    def put(self, path, data):
        import json
        from urllib.request import Request, urlopen
        req = Request(f"http://{lab.HOST}:{lab.PORT}/v2{path}", headers=self.headers, method="PUT",
                      data=json.dumps(data).encode())
        with urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"null")


def busy_projects(g):
    out = []
    for p in g.call("/projects"):
        if p["name"] != PROJECT and p.get("status") == "opened":
            started = [n["name"] for n in g.call(f"/projects/{p['project_id']}/nodes") if n["status"] == "started"]
            if started:
                out.append(f"{p['name']}: {len(started)} node đang chạy")
    return out


def build(g):
    sys.path.insert(0, str(ROOT / "configurations/generator"))
    import gen_dc_underlay
    _, wiring = gen_dc_underlay.build()
    templates = g.call("/templates")
    router = [t for t in templates if re.match(r"Cisco IOSv \d", t["name"])]
    switch = [t for t in templates if re.search(r"IOSv ?L2|vios.?l2", t["name"], re.I)]
    if len(router) != 1 or len(switch) != 1:
        sys.exit("Không xác định được đúng một template IOSv và một IOSvL2. Có: " + ", ".join(t["name"] for t in templates))
    want = {n: router[0] for n in ROUTERS} | {STUB: switch[0]}
    todo = [n for n in want if n not in g.nodes]
    lab.confirm(f"Dùng template '{router[0]['name']}' và '{switch[0]['name']}'. Tạo {len(todo)} node trong {PROJECT}.")
    for n in todo:
        x, y = POS[n]
        node = g.call(f"{g.path}/templates/{want[n]['template_id']}", {"x": x, "y": y, "compute_id": "local"})
        g.put(f"{g.path}/nodes/{node['node_id']}", {"name": n})
        print("đã tạo", n)
    g.refresh()
    links = g.call(g.path + "/links")
    have = [{(e["node_id"], e["adapter_number"]) for e in link["nodes"]} for link in links]

    def adapter(port):
        slot, num = map(int, port.replace("GigabitEthernet", "").split("/"))
        return slot * 4 + num if slot else num          # IOSvL2 có 4 cổng/slot; IOSv đánh số liên tục

    for a, pa, b, pb in wiring:
        ends = {(g.nodes[a]["node_id"], adapter(pa)), (g.nodes[b]["node_id"], adapter(pb))}
        if ends in have:
            continue
        g.call(g.path + "/links", {"nodes": [{"node_id": nid, "adapter_number": ad, "port_number": 0} for nid, ad in ends]})
        print(f"đã nối {a} {pa} — {b} {pb}")
    print("Xong. Mở project trong GNS3 để xem sơ đồ; chạy tiếp: python3 lab/tools/n1_dc.py run")


def bootstrap(g, name, log, limit=900):
    """Qua hộp thoại cấu hình ban đầu của IOS tới dấu nhắc #; đặt hostname nếu còn 'Router'/'Switch'."""
    n = g.nodes[name]
    s = socket.create_connection((lab.HOST, n["console"]), timeout=10)
    s.settimeout(1)
    buf, end, last_nudge = "", time.monotonic() + limit, 0
    while time.monotonic() < end:
        try:
            chunk = s.recv(65536)
            buf += lab.Console.clean(chunk)
        except socket.timeout:
            pass
        tail = buf[-300:]
        if re.search(r"initial configuration dialog\? \[yes/no\]: ?$", tail):
            s.sendall(b"no\r"); buf = ""
        elif re.search(r"terminate autoinstall\? \[yes\]: ?$", tail):
            s.sendall(b"yes\r"); buf = ""
        elif re.search(r"(?:^|\n)[\w.-]+>\s*$", tail):
            s.sendall(b"enable\r"); buf = ""
        elif m := re.search(r"(?:^|\n)([\w.-]+)(\(config[^)]*\))?#\s*$", tail):
            if m[2]:
                s.sendall(b"end\r"); buf = ""; continue
            if m[1] != name:
                s.sendall(f"configure terminal\rhostname {name}\rend\r".encode()); buf = ""
                time.sleep(2)
                continue
            log(f"\n===== {datetime.now():%Y-%m-%d %H:%M:%S} {name} sẵn sàng =====\n")
            s.close()
            return
        elif time.monotonic() - last_nudge > 15:
            s.sendall(b"\r"); last_nudge = time.monotonic()
    s.close()
    raise RuntimeError(f"{name}: sau {limit // 60} phút vẫn chưa tới dấu nhắc IOS.")


def push(g, name, log):
    c = g.console(name, log)
    c.run("configure terminal")
    for block in lab.blocks(CFG / f"{name}.cfg"):
        for line in block:
            out = c.run(line)
            bad = CLI_ERROR.search(out)
            if bad:
                c.run("end")
                c.close()
                raise RuntimeError(f"{name}: '{line.strip()}' -> {bad[0]}")
    c.run("end")
    c.run("write memory", 60)
    c.close()
    print("  đã nạp và lưu", name, flush=True)


def run(g):
    busy = busy_projects(g)
    if busy:
        print("Project khác đang chạy node:", "; ".join(busy))
        lab.confirm("Host 16 GB có thể thiếu RAM. Vẫn tiếp tục?")
    names = ROUTERS + [STUB]
    missing = [n for n in names if n not in g.nodes]
    if missing:
        sys.exit("Thiếu node: " + ", ".join(missing) + ". Chạy build trước.")
    lab.confirm(f"Bật {len(names)} node trong {PROJECT} (~4 GiB RAM), nạp cấu hình và kiểm thử khoảng 20 phút.")
    path = lab.evidence(f"dc/N1_underlay_{PROJECT}")
    log = lab.recorder(path)
    results = []

    def check(title, ok, detail=""):
        results.append((title, ok, detail))
        print(("ĐẠT " if ok else "SAI ") + title + (f" ({detail})" if detail else ""), flush=True)

    for n in names:
        if g.nodes[n]["status"] != "started":
            g.call(f"{g.path}/nodes/{g.nodes[n]['node_id']}/start", {})
            print("đã bật", n, flush=True)
            time.sleep(20)
    g.refresh()
    print("Chờ IOS boot (5–10 phút)...", flush=True)
    for n in names:
        bootstrap(g, n, log)
        print("  sẵn sàng:", n, flush=True)
    for n in ROUTERS:
        push(g, n, log)
    boundary = True
    try:
        push(g, STUB, log)
    except RuntimeError as e:
        # IOSvL2 có thể không nhận NSSA (rủi ro R4): vẫn kiểm underlay, ghi biên là không đạt.
        boundary = False
        check("DIST01-STUB nhận cấu hình biên NSSA", False, str(e))
    print("Chờ OSPF hội tụ 20 giây...", flush=True)
    time.sleep(20)

    con = {n: g.console(n, log) for n in names}
    # 1. Láng giềng underlay
    for n in ROUTERS:
        out = con[n].run("show ip ospf neighbor")
        want = [RID[p] for p in PEERS[n]]
        full = [p for p in want if re.search(rf"^{re.escape(p)}\s+\d+\s+FULL", out, re.M)]
        check(f"{n}: OSPF 200 FULL với {len(full)}/2 láng giềng", len(full) == 2)
    # 2. ECMP và ping VTEP–VTEP
    for a, b, lo1, hops in (("TVI-HQ-LEAF01", "TVI-HQ-LEAF02", "10.10.200.34", ("10.10.201.0", "10.10.201.4")),
                            ("TVI-HQ-LEAF02", "TVI-HQ-LEAF01", "10.10.200.33", ("10.10.201.2", "10.10.201.6"))):
        out = con[a].run(f"show ip route {lo1}")
        check(f"{a}: {lo1} có 2 đường ECMP qua hai spine", all(h in out for h in hops))
        out = con[a].run(f"ping {lo1} source Loopback1 repeat 50", 60)
        check(f"{a}: ping VTEP {lo1} từ Loopback1", "Success rate is 100 percent" in out)
    out = con["TVI-HQ-LEAF01"].run("traceroute 10.10.200.34 source Loopback1 numeric timeout 1 probe 1", 60)
    check("LEAF01 → LEAF02 đi qua đúng một spine", bool(re.search(r"^\s*1 10\.10\.201\.[04] ", out, re.M)))

    # 3. Mất SPINE01 trong lúc ping liên tục
    leaf = con["TVI-HQ-LEAF01"]
    leaf.sock.sendall(b"ping 10.10.200.34 source Loopback1 repeat 100000 timeout 1\r")
    time.sleep(8)
    t0 = datetime.now()
    spine = con["TVI-HQ-SPINE01"]
    for cmd in ("configure terminal", "interface range GigabitEthernet0/0 - 1", "shutdown", "end"):
        spine.run(cmd)
    time.sleep(20)
    for cmd in ("configure terminal", "interface range GigabitEthernet0/0 - 1", "no shutdown", "end"):
        spine.run(cmd)
    time.sleep(20)
    leaf.sock.sendall(b"\x1e")                     # Ctrl+Shift+6: dừng ping của IOS
    raw = leaf.read(30)
    leaf.run("")
    # Lấy số của chính IOS; đếm dấu chấm dễ lẫn với "..." trong log hệ thống.
    m = re.search(r"Success rate is \d+ percent \((\d+)/(\d+)\)", raw)
    got, sent = (int(m[1]), int(m[2])) if m else (0, 0)
    lost = sent - got
    check(f"Mất SPINE01 lúc {t0:%H:%M:%S}: mất {lost}/{sent} gói (~{lost} s với timeout 1 s)",
          sent > 100 and lost <= 5)
    time.sleep(5)
    out = leaf.run("show ip route 10.10.200.34")
    check("Sau khi bật lại SPINE01: ECMP trở lại", "10.10.201.0" in out and "10.10.201.4" in out)

    # 4. Biên HQ–DC: OSPF area 1 NSSA giữa DIST01 (IOSvL2) và LEAF01 VRF TENANT1
    if not boundary:
        return finish(con, results, log, path)
    stub = con[STUB]
    out = stub.run("show ip ospf neighbor")
    check("DIST01-STUB: FULL với LEAF01 (10.10.201.18)", bool(re.search(r"^10\.10\.201\.18\s+\d+\s+FULL", out, re.M)))
    out = stub.run("show ip route 10.10.204.0 255.255.252.0 longer-prefixes")
    check("DIST01-STUB: học tenant 10.10.204.0/24 (O N2) và có summary /22",
          bool(re.search(r"O N2\s+10\.10\.204\.0", out)) and "10.10.204.0/22" in out)
    out = leaf.run("show ip route vrf TENANT1 0.0.0.0")
    check("LEAF01 VRF TENANT1: nhận default từ ABR (NSSA no-summary)", "ospf 210" in out)
    out = leaf.run("ping vrf TENANT1 10.10.0.1 source Loopback110 repeat 20", 60)
    check("Tenant 10.10.204.1 ping Loopback0 của DIST01", "Success rate is 100 percent" in out)
    stub.run("show ip ospf database nssa-external")
    finish(con, results, log, path)


def finish(con, results, log, path):
    for c in con.values():
        c.close()
    ok = sum(r[1] for r in results)
    log("\n===== TÓM TẮT =====\n" + "".join(f"{'DAT' if r[1] else 'SAI'} | {r[0]}\n" for r in results))
    print(f"\n{ok}/{len(results)} kiểm tra đạt. Evidence: {path.relative_to(ROOT)}")
    print("Gửi file evidence để ghi kết quả. Tắt node: python3 lab/tools/n1_dc.py stop")


def projects(g):
    """Liệt kê project đang mở và số cổng console chúng giữ (dải 5000–5099)."""
    used = 0
    for p in g.call("/projects"):
        if p.get("status") != "opened":
            continue
        nodes = g.call(f"/projects/{p['project_id']}/nodes")
        ports = sum(1 for n in nodes if n.get("console"))
        used += ports
        started = sum(n["status"] == "started" for n in nodes)
        print(f"{p['name']:28} {len(nodes):3} node, {started:3} đang chạy, giữ {ports:3} cổng console")
    print(f"Tổng {used} cổng đang bị giữ; project mới cần 5.")


def close(g, name):
    found = [p for p in g.call("/projects") if p["name"] == name and p.get("status") == "opened"]
    if not found:
        sys.exit(f"Không có project đang mở tên {name}.")
    nodes = g.call(f"/projects/{found[0]['project_id']}/nodes")
    # cloud/nat/switch ảo của GNS3 luôn "started" nhưng không phải máy đang chạy
    started = [n["name"] for n in nodes if n["status"] == "started"
               and n["node_type"] not in ("cloud", "nat", "ethernet_switch", "ethernet_hub")]
    if started:
        sys.exit(f"{name} còn node đang chạy ({', '.join(started[:5])}...). Không đóng; hỏi người đang dùng.")
    lab.confirm(f"Đóng {name} ({len(nodes)} node, đều đang tắt). Không xóa gì; mở lại trong GNS3 là dùng tiếp.")
    g.call(f"/projects/{found[0]['project_id']}/close", {})
    print("đã đóng", name)


def inspect(g, project):
    """Chỉ đọc: image và dây của các node DC/DIST trong một project khác (vd bản tích hợp)."""
    found = [p for p in g.call("/projects") if p["name"] == project]
    if not found:
        sys.exit(f"Không có project {project}.")
    path = f"/projects/{found[0]['project_id']}"
    nodes = {n["node_id"]: n for n in g.call(path + "/nodes")}
    want = re.compile(r"SPINE|LEAF|DCHOST|HQ-DIST0")
    for n in sorted(nodes.values(), key=lambda x: x["name"]):
        if want.search(n["name"]):
            pr = n.get("properties") or {}
            image = pr.get("hda_disk_image") or pr.get("image") or n.get("node_type")
            print(f"{n['name']:18} {n['status']:8} {n['node_type']:6} RAM {pr.get('ram', '-')!s:>5}  {image}")
    print("--- dây")
    for link in g.call(path + "/links"):
        ends = [(nodes[e["node_id"]]["name"], e.get("label", {}).get("text") or f"a{e['adapter_number']}/p{e['port_number']}")
                for e in link["nodes"] if e["node_id"] in nodes]
        if any(want.search(x) for x, _ in ends):
            print("  " + " — ".join(f"{x} {y}" for x, y in ends))


def stop(g):
    for n in g.nodes.values():
        if n["status"] == "started":
            g.call(f"{g.path}/nodes/{n['node_id']}/stop", {})
            print("đã tắt", n["name"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("build", "run", "stop", "projects", "close", "inspect"))
    ap.add_argument("name", nargs="?", help="tên project cho lệnh close")
    a = ap.parse_args()
    if a.cmd == "close" and not a.name:
        sys.exit('Cần tên project, ví dụ: close "N2-T14-restore-20261219"')
    try:
        g = Gns3(create=a.cmd == "build")
        if a.cmd == "close":
            close(g, a.name)
        elif a.cmd == "inspect":
            inspect(g, a.name or "TVI-Final-Integrated")
        else:
            {"build": build, "run": run, "stop": stop, "projects": projects}[a.cmd](g)
    except lab.HTTPError as e:
        sys.exit("Sai tài khoản GNS3." if e.code == 401 else f"GNS3 trả lỗi {e.code}: {e.read().decode(errors='replace')[:300]}")
    except (lab.URLError, OSError, RuntimeError) as e:
        sys.exit(f"Lỗi: {e}")


if __name__ == "__main__":
    main()
