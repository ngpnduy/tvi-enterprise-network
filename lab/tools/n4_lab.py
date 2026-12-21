#!/usr/bin/env python3
"""Chạy phần Người 4 trên project GNS3 từ máy có Tailscale. Chỉ cần Python 3.

    python3 lab/tools/n4_lab.py addpc               # thêm PC40, IOT50 tại HQ nếu chưa có
    python3 lab/tools/n4_lab.py auto                # HQ: bật node, cài SRV01, nạp ACL, chạy T08
    python3 lab/tools/n4_lab.py t15                 # sau khi có SRV02
    python3 lab/tools/n4_lab.py status
    python3 lab/tools/n4_lab.py start hq            # hoặc: start hq wan
    python3 lab/tools/n4_lab.py push TVI-HQ-DIST01 prepare
    python3 lab/tools/n4_lab.py push TVI-HQ-DIST01 apply --only Vlan40
    python3 lab/tools/n4_lab.py push TVI-HQ-DIST01 apply
    python3 lab/tools/n4_lab.py push TVI-HQ-DIST01 rollback
    python3 lab/tools/n4_lab.py t08 HQ [--wan]
    python3 lab/tools/n4_lab.py show TVI-HN-EDGE01 "show ip nat translations" --save wan/T07_nat
    python3 lab/tools/n4_lab.py save TVI-HQ-DIST01  # write memory, sau khi test đạt

Mật khẩu (GNS3 API, labadmin) hỏi lúc chạy, không lưu và không in. Script chỉ write memory
khi được xác nhận và không sửa tests/test-matrix.csv.
"""
import argparse
import base64
import json
import os
import re
import socket
import sys
import time
from datetime import datetime
from getpass import getpass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
HOST = os.environ.get("TVI_GNS3_HOST", "100.119.42.5")
PORT = int(os.environ.get("TVI_GNS3_PORT", "80"))
FOLDER = {"HQ": "hq", "HN": "hanoi", "DN": "danang"}
STEP = {"prepare": "1_prepare", "apply": "2_apply", "rollback": "rollback"}
SITE_NODES = ("DIST01", "DIST02", "ACC01", "ACC02", "SRV01", "SRV02", "PC10", "PC20", "PC40", "IOT50")
WAN_NODES = ("TVI-ISPA-R01", "TVI-HQ-EDGE01", "TVI-HN-EDGE01", "TVI-INET-SRV01")
IOS_PROMPT = re.compile(r"(?:^|\n)([\w.-]+)(?:\([^)\n]*\))?([>#]) ?$")
VPCS_PROMPT = re.compile(r"(?:^|\n)[\w.\[\]-]+> ?$")
CLI_ERROR = re.compile(r"^(% ?(?!\w+-\d-).*|Hardware failure.*|.*Invalid input detected.*)$", re.M)
DNS_NAME = "tvi-hq-srv01.lab.tvi.test"


class Gns3:
    def __init__(self, project):
        user = input(f"GNS3 API username ({HOST}): ").strip()
        token = base64.b64encode(f"{user}:{getpass('GNS3 API password: ')}".encode()).decode()
        self.headers = {"Authorization": "Basic " + token, "Content-Type": "application/json"}
        found = [p for p in self.call("/projects") if p["name"] == project]
        if len(found) != 1:
            sys.exit(f"Không thấy đúng một project tên {project}.")
        self.path = f"/projects/{found[0]['project_id']}"
        if found[0]["status"] != "opened":
            self.call(self.path + "/open", {})
        self.refresh()

    def call(self, path, data=None):
        req = Request(f"http://{HOST}:{PORT}/v2{path}", headers=self.headers,
                      method="GET" if data is None else "POST", data=None if data is None else json.dumps(data).encode())
        with urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"null")

    def refresh(self):
        self.nodes = {n["name"]: n for n in self.call(self.path + "/nodes")}

    def console(self, name, log):
        n = self.nodes.get(name)
        if not n:
            sys.exit(f"Project không có node {name}.")
        if n["status"] != "started":
            sys.exit(f"{name} đang tắt; chạy lệnh start trước.")
        return Console(name, n["console"], n["node_type"] == "vpcs", log)


class Console:
    def __init__(self, name, port, vpcs, log):
        self.name, self.vpcs, self.log = name, vpcs, log
        self.prompt = VPCS_PROMPT if vpcs else IOS_PROMPT
        self.sock = socket.create_connection((HOST, port), timeout=10)
        self.sock.settimeout(0.3)
        self.log(f"\n===== {datetime.now():%Y-%m-%d %H:%M:%S} {name} =====\n")
        out = self.read(8, wake=True)
        if not vpcs:
            m = self.prompt.search(out)
            if not m:
                raise RuntimeError(f"{name}: console không ở dấu nhắc IOS (đang boot hoặc đòi đăng nhập). Mở console kiểm tra.")
            if m[1] != name:
                raise RuntimeError(f"Console này là {m[1]}, không phải {name}. Dừng.")
            if m[2] == ">":
                out = self.run("enable")
                if not self.prompt.search(out) or self.prompt.search(out)[2] != "#":
                    raise RuntimeError(f"{name}: cần vào enable bằng tay trước.")
            if "(" in m[0]:
                self.run("end")
            self.run("terminal length 0")

    def read(self, timeout, wake=False):
        """Đọc tới khi thấy dấu nhắc và console im lặng; log xen vào thì gõ Enter để lấy lại dấu nhắc."""
        buf, start, last = b"", time.monotonic(), time.monotonic()
        if wake:
            self.sock.sendall(b"\r")
        while True:
            try:
                chunk = self.sock.recv(65536)
                if not chunk:
                    raise RuntimeError(f"{self.name}: console bị đóng.")
                buf, last = buf + chunk, time.monotonic()
                continue
            except socket.timeout:
                pass
            text = self.clean(buf)
            if self.prompt.search(text):
                self.log(text)
                return text
            now = time.monotonic()
            if now - start > timeout:
                self.log(text + "\n[hết thời gian chờ]\n")
                return text
            if not self.vpcs and buf and now - last > 4:
                self.sock.sendall(b"\r")
                last = now

    @staticmethod
    def clean(raw):
        raw = re.sub(rb"\xff[\xfb-\xfe].|\xff\xfa.*?\xff\xf0", b"", raw, flags=re.S)
        text = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", raw.decode("utf-8", "replace"))
        return text.replace("\r", "").replace("\x00", "")

    def run(self, command, timeout=30):
        self.sock.sendall(command.encode() + b"\r")
        return self.read(timeout)

    def close(self):
        self.sock.close()


class Linux(Console):
    """Console Ubuntu: đăng nhập labadmin và mở sudo. Mật khẩu không bị echo nên không vào log."""

    def __init__(self, name, port, password, log):
        self.name, self.vpcs, self.log = name, True, log
        self.prompt = re.compile(r"(?:[$#>] ?|login: ?|[Pp]assword[^\n]*: ?)$")
        self.sock = socket.create_connection((HOST, port), timeout=10)
        self.sock.settimeout(0.3)
        out = self.read(15, wake=True)
        if re.search(r"login: ?$", out):
            self.run("labadmin")
            out = self.run(password, 40)
        if not re.search(r"[$#] ?$", out):
            raise RuntimeError(f"{name}: không đăng nhập được (sai mật khẩu hoặc máy chưa boot xong).")
        host = self.run("hostname -s")
        if name.lower() not in host:
            raise RuntimeError(f"Console này không phải {name}. Dừng.")
        if re.search(r"[Pp]assword[^\n]*: ?$", self.run("sudo -v")):
            out = self.run(password)
            if not re.search(r"[$#] ?$", out):
                raise RuntimeError(f"{name}: sudo từ chối mật khẩu.")

    def close(self):
        self.run("sudo -k")
        self.sock.sendall(b"exit\r")
        self.sock.close()


def linux(g, name, password, log):
    n = g.nodes.get(name)
    if not n or n["status"] != "started":
        sys.exit(f"{name} không có trong project hoặc đang tắt.")
    return Linux(name, n["console"], password, log)


def blocks(path):
    """Tách file .cfg theo dòng '!' ; bỏ chú thích và 'end'."""
    out = [[]]
    for line in path.read_text().splitlines():
        if line == "!":
            out.append([])
        elif line.strip() and not line.startswith("!") and line != "end":
            out[-1].append(line)
    return [b for b in out if b]


def recorder(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    f = path.open("a", encoding="utf-8")

    def log(text):
        f.write(re.sub(r"(?im)^(\s*(?:username .*? (?:secret|password)|enable (?:secret|password)|.*pre-shared-key.*?|snmp-server community) ?).*$",
                       r"\1<da bo>", text))
        f.flush()
    return log


def evidence(stem):
    return ROOT / "tests/evidence" / f"{stem}_{datetime.now():%Y-%m-%d_%H%M%S}.txt"


def confirm(text):
    if input(text + " Gõ 'yes' để tiếp tục: ").strip() != "yes":
        sys.exit("Đã hủy.")


def start(g, groups, ask=True):
    want = [f"TVI-{s.upper()}-{n}" for s in groups if s != "wan" for n in SITE_NODES]
    want += list(WAN_NODES) if "wan" in groups else []
    todo = [n for n in want if n in g.nodes and g.nodes[n]["status"] != "started"]
    print("Không có trong project:", ", ".join(n for n in want if n not in g.nodes) or "không")
    if not todo:
        return print("Mọi node cần dùng đã bật.")
    if ask:
        confirm("Sẽ bật: " + ", ".join(todo) + ". Host chỉ có 16 GB RAM và dùng chung.")
    for n in todo:
        g.call(f"{g.path}/nodes/{g.nodes[n]['node_id']}/start", {})
        print("đã bật", n, flush=True)
        if g.nodes[n]["node_type"] == "qemu":
            time.sleep(15)
    print("Chờ 3–5 phút cho switch boot xong rồi mới push.")


def push(g, name, step, only=None, vty=False, ask=True):
    site = name.split("-")[1]
    path = ROOT / f"configurations/n4/{FOLDER.get(site, '?')}/{name}_{STEP[step]}.cfg"
    if not path.exists():
        sys.exit(f"Không có {path.name}.")
    todo = blocks(path)
    if only:
        todo = [b for b in todo if any(only.lower() in x.lower().split() for x in b)]
    if step == "apply" and not vty:
        todo = [b for b in todo if not b[0].startswith("line vty")]
        print("Bỏ qua khối VTY; thêm --vty khi đã xác nhận IP quản trị thuộc VLAN 99.")
    if not todo:
        sys.exit("Không có khối nào khớp.")
    if ask:
        confirm(f"{name}: nạp {step}, {len(todo)} khối, {sum(map(len, todo))} dòng.")
    # running-config đầy đủ chứa hash mật khẩu: để trong automation/backups (đã .gitignore).
    stamp = f"{datetime.now():%Y%m%dT%H%M%S}"
    backup = ROOT / f"automation/backups/n4/{name}_{stamp}_before_{step}.cfg"
    c = g.console(name, recorder(evidence(f"security/push_{name}_{step}")))
    running = c.run("show running-config", 90)
    if not re.search(r"^end$", running, re.M):
        sys.exit("Không lấy được running-config đầy đủ; chưa nạp gì.")
    backup.parent.mkdir(parents=True, exist_ok=True)
    backup.write_text(running, encoding="utf-8")
    c.run("configure terminal")
    for i, block in enumerate(todo, 1):
        print(f"  [{i}/{len(todo)}] {block[0]}", flush=True)
        for line in block:
            out = c.run(line)
            bad = CLI_ERROR.search(out)
            if bad and not line.strip().startswith(("no ", "do ")):
                c.run("end")
                hint = "ACL chưa gắn nên chưa ảnh hưởng traffic." if step == "prepare" else f"Chạy rollback: push {name} rollback"
                sys.exit(f"DỪNG tại dòng: {line}\n{bad[0]}\n{hint}\nBản trước khi nạp: {backup.relative_to(ROOT)}")
    c.run("end")
    standby = ""
    if "DIST" in name:
        standby = c.run("show standby brief")
        print(standby)
        print(c.run("show vrrp brief"))
    elif step != "prepare":
        print(c.run("show crypto ikev2 sa"))
        print(c.run("show bgp ipv4 unicast summary"))
    c.close()
    print(f"Xong {name} {step}; CHƯA write memory. Bản trước khi nạp: {backup.relative_to(ROOT)}")
    return standby


def reachable(out):
    # IPv4: "84 bytes from"; IPv6 VPCS: "2001:db8::1 icmp6_seq=1 ttl=62 time=7 ms"; TCP: "Connect 22@..."
    return bool(re.search(r"bytes from|^[0-9a-f:.]+ icmp6?_seq=\d+ ttl=|^Connect\s+\d+@\S+ seq=\d+ ttl=", out, re.M))


def deny_hits(out):
    return {m[1]: int(m[2]) for a in re.split(r"\n(?=Extended IP|IPv6 access)", "\n" + out)
            if (m := re.search(r"access list (TVI-\w+-IN-V[46])[\s\S]*?deny ip(?:v6)? any any \((\d+) match", a))}


def t08(g, site, wan):
    path = evidence(f"security/T08_{site}")
    log = recorder(path)
    node = lambda n: f"TVI-{site}-{n}"
    octet = {"HQ": 10, "HN": 20, "DN": 30}[site]
    results = []

    def check(title, out, want):
        got = reachable(out)
        results.append((title, want, got))
        print(("ĐẠT " if got == want else "SAI ") + f"{title}: {'thông' if got else 'không thông'}", flush=True)

    def routers(when):
        hits = {}
        for d in ("DIST01", "DIST02"):
            c = g.console(node(d), log)
            c.run("show standby brief"); c.run("show vrrp brief")
            hits[d] = deny_hits(c.run("show ip access-lists", 60) + "\n" + c.run("show ipv6 access-list", 60))
            c.close()
        print(f"deny counter {when}: {hits}")
        return hits

    before = routers("trước")
    pcs, ip4, ip6 = {}, {}, {}
    for n in ("PC10", "PC20", "PC40", "IOT50"):
        if g.nodes.get(node(n), {}).get("status") != "started":
            print(f"Bỏ qua {node(n)}: không có hoặc đang tắt.")
            continue
        c = pcs[n] = g.console(node(n), log)
        c.run("ip dhcp -r", 40)
        m = re.search(r"IP/MASK\s*:\s*(\d\S+)/", c.run("show ip"))
        ip4[n] = m[1] if m and m[1] != "0.0.0.0" else None
        c.run("ip auto", 15)
        m = re.search(r"GLOBAL SCOPE\s*:\s*([0-9a-f:]+)/", c.run("show ipv6"), re.I)
        ip6[n] = m[1] if m else None
        results.append((f"{n} nhận DHCP", True, bool(ip4[n])))
        print(f"{n}: IPv4 {ip4[n]}, IPv6 {ip6[n]}")
    ping = lambda n, target, extra="": pcs[n].run(f"ping {target} {extra}".strip(), 60)
    mgmt4, mgmt6 = f"10.{octet}.1.2", f"2001:db8:{octet}:99::2"
    for n in ("PC40", "IOT50"):
        if n not in pcs:
            continue
        out = ping(n, DNS_NAME)
        resolved = "10.10.2.11" in out
        results.append((f"{n} phân giải DNS", True, resolved))
        print(f"{n} phân giải {DNS_NAME}: {'được' if resolved else 'KHÔNG'}")
        check(f"{n} ping SRV01", out, False)
        if ip4.get("PC10"):
            check(f"{n} ping PC10", ping(n, ip4["PC10"]), False)
        check(f"{n} SSH {mgmt4}", ping(n, mgmt4, "-P 6 -p 22"), False)
        if ip6.get("PC10"):
            check(f"{n} ping IPv6 PC10", ping(n, ip6["PC10"]), False)
        check(f"{n} ping IPv6 quản trị", ping(n, mgmt6), False)
        if wan:
            check(f"{n} web Internet", ping(n, "203.0.113.20", "-P 6 -p 80"), n == "PC40")
    if "PC10" in pcs:
        if ip4.get("PC20"):
            check("PC10 ping PC20", ping("PC10", ip4["PC20"]), True)
        if ip6.get("PC20"):
            check("PC10 ping IPv6 PC20", ping("PC10", ip6["PC20"]), True)
        check("PC10 ping SRV01", ping("PC10", "10.10.2.11"), True)
        check(f"PC10 SSH {mgmt4}", ping("PC10", mgmt4, "-P 6 -p 22"), False)
        if wan:
            check("PC10 web Internet", ping("PC10", "203.0.113.20", "-P 6 -p 80"), True)
    for c in pcs.values():
        c.close()
    after = routers("sau")
    log("\n===== TÓM TẮT =====\n" + "".join(f"{'DAT' if w == r else 'SAI'} | {t} | mong doi {w} | thuc te {r}\n" for t, w, r in results)
        + f"deny truoc: {before}\ndeny sau:   {after}\n")
    wrong = sum(w != r for _, w, r in results)
    print(f"\n{len(results) - wrong}/{len(results)} bước đúng mong đợi. Evidence: {path.relative_to(ROOT)}")
    print("Đọc lại file trước khi ghi PASS. Bước 'không thông' chỉ có giá trị khi deny counter tăng.")
    total = lambda h, acl: sum(x.get(acl, 0) for x in h.values())
    still = [a for a in ("TVI-GUEST-IN-V4", "TVI-IOT-IN-V4") if total(after, a) <= total(before, a)]
    if still:
        print("Counter KHÔNG tăng:", ", ".join(still))
    return not wrong and not still and len(pcs) == 4


def add_pcs(g, ask=True):
    """Thêm PC40 và IOT50 tại HQ theo link-map (HQ-ACC-03, HQ-ACC-05) nếu project chưa có."""
    want = {"TVI-HQ-PC40": ("TVI-HQ-ACC01", 1, 2), "TVI-HQ-IOT50": ("TVI-HQ-ACC02", 1, 1)}
    missing = [n for n in want if n not in g.nodes]
    links = g.call(g.path + "/links")
    ends = [{(e["node_id"], e["adapter_number"], e["port_number"]) for e in link["nodes"]} for link in links]
    used = set().union(*ends) if ends else set()
    pc10 = g.nodes["TVI-HQ-PC10"]
    # Đối chiếu cách đánh số: PC10 phải nằm ở ACC01 Gi1/0 = adapter 4, port 0.
    if not any({(pc10["node_id"], 0, 0), (g.nodes["TVI-HQ-ACC01"]["node_id"], 4, 0)} == e for e in ends):
        sys.exit("PC10 không nối ACC01 Gi1/0 như link-map; không tự thêm máy. Gửi output này để xem lại.")
    plan = []
    for name, (switch, slot, port) in want.items():
        end = (g.nodes[switch]["node_id"], slot * 4 + port, 0)
        pc = g.nodes.get(name)
        if pc and any({(pc["node_id"], 0, 0), end} == e for e in ends):
            continue
        if end in used or (pc and any((pc["node_id"], 0, 0) in e for e in ends)):
            sys.exit(f"{switch} Gi{slot}/{port} hoặc {name} đã nối chỗ khác; không tự sửa.")
        plan.append((name, switch, slot, port, end))
    if not plan:
        return print("PC40 và IOT50 đã có và nối đúng cổng.")
    if ask:
        confirm("Sẽ thêm vào project: " + "; ".join(f"{n} nối {s} Gi{a}/{b}" for n, s, a, b, _ in plan) + ".")
    for name, switch, slot, port, end in plan:
        if name in missing:
            at = g.nodes[switch]
            g.call(g.path + "/nodes", {"name": name, "node_type": "vpcs", "compute_id": pc10["compute_id"],
                                       "x": at["x"] + 60, "y": at["y"] + 150})
            g.refresh()
        g.call(g.path + "/links", {"nodes": [
            {"node_id": g.nodes[name]["node_id"], "adapter_number": 0, "port_number": 0},
            {"node_id": end[0], "adapter_number": end[1], "port_number": end[2]}]})
        print(f"đã thêm {name} ↔ {switch} Gi{slot}/{port}")


def wait_boot(g, names):
    print("Chờ switch boot (tối đa 10 phút)...", flush=True)
    end = time.monotonic() + 600
    for name in names:
        while True:
            try:
                g.console(name, lambda text: None).close()
                print("  sẵn sàng:", name, flush=True)
                break
            except (RuntimeError, OSError) as e:
                if time.monotonic() > end:
                    raise RuntimeError(f"{name} chưa sẵn sàng: {e}")
                time.sleep(10)


def install_srv(g, name, password):
    sys.path.insert(0, str(ROOT / "configurations/generator"))
    import gen_n4
    which = name[-5:].lower()
    quiet = lambda text: None
    c = linux(g, name, password, quiet)
    old = c.run("sudo cat /etc/kea/kea-dhcp4.conf", 20)
    keep = ROOT / f"automation/backups/n4/{name}_{datetime.now():%Y%m%dT%H%M%S}_kea-dhcp4.conf"
    keep.parent.mkdir(parents=True, exist_ok=True)
    keep.write_text(old, encoding="utf-8")
    print(f"Đã lưu cấu hình Kea cũ: {keep.relative_to(ROOT)}. Đang chép file sang {name}...", flush=True)
    for line in gen_n4.bundle(gen_n4.build(), which).splitlines():
        c.run(line)
    if "FILE_OK" not in c.run(f"gzip --version >/dev/null; test -s ~/tvi-n4/{which}/install.sh && echo FILE_''OK"):
        raise RuntimeError(f"{name}: chép file không thành công.")
    c.run(f"cd ~/tvi-n4/{which}")
    if which == "srv01":
        c.run("sudo test -e /root/tvi-n4-secrets/kea-ha.pass || sudo ./install.sh secrets", 30)
    c.log = recorder(evidence(f"services/install_{name}"))
    out = c.run("sudo ./install.sh apply", 120)
    c.close()
    print(out)
    if "XONG" not in out:
        raise RuntimeError(f"{name}: cài dịch vụ chưa thành công; script trên server đã tự khôi phục.")


def auto(g):
    """HQ: bật node → SRV01 → ACL trên hai DIST → T08. Lỗi giữa chừng thì tự rollback ACL."""
    confirm("Cả nhóm biết bạn đang dùng N2-dev và không ai chạy project khác?")
    confirm("Người 2 đã đồng ý cho nạp relay và ACL lên HQ-DIST01/02?")
    password = getpass("Mật khẩu labadmin của SRV01: ")
    dists = ("TVI-HQ-DIST01", "TVI-HQ-DIST02")
    add_pcs(g)
    start(g, ["hq"], ask=False)
    g.refresh()
    wait_boot(g, dists + ("TVI-HQ-ACC01", "TVI-HQ-ACC02"))
    install_srv(g, "TVI-HQ-SRV01", password)
    touched = False
    try:
        for step in ("prepare", "apply"):
            for d in dists:
                touched = True
                standby = push(g, d, step, ask=False)
                if step == "apply" and d.endswith("1") and "Active" not in standby:
                    raise RuntimeError("DIST01 không còn vai trò HSRP Active.")
        passed = t08(g, "HQ", False)
    except (SystemExit, RuntimeError, OSError, KeyboardInterrupt) as e:
        print(f"\nLỖI: {e}", flush=True)
        if touched:
            print("Đang gỡ ACL khỏi hai DIST...")
            for d in dists:
                try:
                    push(g, d, "rollback", ask=False)
                except (SystemExit, RuntimeError, OSError) as e2:
                    print(f"Rollback {d} chưa xong: {e2}. Cấu hình cũ vẫn ở startup-config; khởi động lại node để trở về.")
        sys.exit("Dừng. Chưa write memory.")
    if not passed:
        sys.exit("T08 chưa đạt. ACL đang nằm trong running-config, CHƯA lưu. Gửi file evidence để xem; gỡ bằng: push <DIST> rollback")
    confirm("T08 đạt. Lưu cấu hình hai DIST vào startup-config?")
    for d in dists:
        print(g.console(d, lambda text: None).run("write memory", 60))


def t15(g):
    password = {n: getpass(f"Mật khẩu labadmin của {n}: ") for n in ("TVI-HQ-SRV01", "TVI-HQ-SRV02")}
    confirm("Sẽ dừng Kea và BIND trên SRV01 khoảng 2 phút.")
    path = evidence("services/T15_HQ")
    log = recorder(path)
    results = []

    def check(title, ok):
        results.append((title, ok))
        print(("ĐẠT " if ok else "SAI ") + title, flush=True)

    s1, s2 = (linux(g, n, password[n], log) for n in password)
    pc = {n: g.console(f"TVI-HQ-{n}", log) for n in ("PC10", "PC20")}
    state = lambda c: (re.findall(r"to ([A-Z-]+) state", c.run(
        "sudo journalctl -u kea-dhcp4-server -b --no-pager -o cat | grep HA_STATE_TRANSITION | tail -n 1")) or ["?"])[-1]

    def wait(c, want, limit=90):
        t0 = time.monotonic()
        while time.monotonic() - t0 < limit:
            if state(c) == want:
                return round(time.monotonic() - t0)
            time.sleep(2)

    def lease(n):
        pc[n].run("ip dhcp -r", 60)
        out = pc[n].run("show ip")
        get = lambda key: (re.search(key + r"\s*:\s*([\d.]+)", out) or [None, None])[1]
        return get("IP/MASK"), get("DHCP SERVER")

    check("Hai server HOT-STANDBY", wait(s1, "HOT-STANDBY") is not None and wait(s2, "HOT-STANDBY") is not None)
    ip10, _ = lease("PC10")
    check(f"PC10 nhận {ip10}", bool(ip10) and ip10 != "0.0.0.0")
    try:
        s1.run("date; sudo systemctl stop kea-dhcp4-server named", 40)
        took = wait(s2, "PARTNER-DOWN")
        check(f"SRV02 tiếp quản sau khoảng {took} giây", took is not None)
        ip20, server = lease("PC20")
        check(f"PC20 nhận {ip20} từ {server}", server == "10.10.2.12")
        again, _ = lease("PC10")
        check(f"PC10 giữ IP ({again})", again == ip10)
        pc["PC20"].run("ip dns 10.10.2.12")
        check("DNS qua SRV02", "10.10.2.12" in pc["PC20"].run("ping tvi-hq-srv02.lab.tvi.test", 40).split("\n", 1)[-1])
    finally:
        s1.run("date; sudo systemctl start kea-dhcp4-server named", 40)
    time.sleep(10)
    back = wait(s1, "HOT-STANDBY")
    check("SRV01 trở lại HOT-STANDBY", back is not None and wait(s2, "HOT-STANDBY") is not None)
    for c in (s1, s2):
        rows = re.findall(r"^(10\.[\d.]+),([0-9a-f:]{17}),", c.run("sudo cat /var/lib/kea/kea-leases4.csv", 20), re.M)
        macs = {}
        for ip, mac in rows:
            macs.setdefault(ip, set()).add(mac)
        check(f"{c.name}: có {len(macs)} IP, không IP nào hai MAC", bool(macs) and all(len(m) == 1 for m in macs.values()))
    for c in (s1, s2, *pc.values()):
        c.close()
    log("\n===== TÓM TẮT =====\n" + "".join(f"{'DAT' if ok else 'SAI'} | {t}\n" for t, ok in results))
    print(f"\n{sum(ok for _, ok in results)}/{len(results)} bước đạt. Evidence: {path.relative_to(ROOT)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default="N2-dev")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("status", "addpc", "auto", "t15"):
        sub.add_parser(name)
    p = sub.add_parser("install"); p.add_argument("node", choices=("TVI-HQ-SRV01", "TVI-HQ-SRV02"))
    p = sub.add_parser("start"); p.add_argument("groups", nargs="+", choices=("hq", "hn", "dn", "wan"))
    p = sub.add_parser("push"); p.add_argument("node"); p.add_argument("step", choices=STEP)
    p.add_argument("--only"); p.add_argument("--vty", action="store_true")
    p = sub.add_parser("t08"); p.add_argument("site", choices=FOLDER); p.add_argument("--wan", action="store_true")
    p = sub.add_parser("show"); p.add_argument("node"); p.add_argument("commands", nargs="+"); p.add_argument("--save")
    p = sub.add_parser("save"); p.add_argument("node")
    a = ap.parse_args()
    try:
        g = Gns3(a.project)
        if a.cmd == "status":
            for n in sorted(g.nodes.values(), key=lambda x: x["name"]):
                print(f"{n['name']:24} {n['status']:8} console {n['console']}")
        elif a.cmd in ("addpc", "auto", "t15"):
            {"addpc": add_pcs, "auto": auto, "t15": t15}[a.cmd](g)
        elif a.cmd == "install":
            password = getpass(f"Mật khẩu labadmin của {a.node}: ")
            confirm(f"Cài lại DHCP/DNS/NTP/Syslog trên {a.node}.")
            install_srv(g, a.node, password)
        elif a.cmd == "start":
            start(g, a.groups)
        elif a.cmd == "push":
            push(g, a.node, a.step, a.only, a.vty)
        elif a.cmd == "t08":
            t08(g, a.site, a.wan)
        elif a.cmd == "show":
            if any(not c.startswith(("show ", "ping ", "trace", "clear counters")) for c in a.commands):
                sys.exit("Lệnh show chỉ nhận show/ping/trace/clear counters.")
            c = g.console(a.node, recorder(evidence(a.save)) if a.save else (lambda text: None))
            for x in a.commands:
                print(c.run(x, 90))
        elif a.cmd == "save":
            confirm(f"{a.node}: ghi running-config vào startup-config.")
            print(g.console(a.node, lambda text: None).run("write memory", 60))
    except HTTPError as e:
        sys.exit("Sai tài khoản GNS3." if e.code == 401 else f"GNS3 trả lỗi {e.code}: {e.read().decode(errors='replace')[:200]}")
    except (URLError, OSError, RuntimeError) as e:
        sys.exit(f"Lỗi: {e}. Kiểm tra Tailscale và trạng thái node.")


if __name__ == "__main__":
    main()
