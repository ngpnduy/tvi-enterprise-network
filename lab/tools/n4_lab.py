#!/usr/bin/env python3
"""Chạy phần Người 4 trên project GNS3 từ máy có Tailscale. Chỉ cần Python 3.

    python3 lab/tools/n4_lab.py status
    python3 lab/tools/n4_lab.py start hq            # hoặc: start hq wan
    python3 lab/tools/n4_lab.py push TVI-HQ-DIST01 prepare
    python3 lab/tools/n4_lab.py push TVI-HQ-DIST01 apply --only Vlan40
    python3 lab/tools/n4_lab.py push TVI-HQ-DIST01 apply
    python3 lab/tools/n4_lab.py push TVI-HQ-DIST01 rollback
    python3 lab/tools/n4_lab.py t08 HQ [--wan]
    python3 lab/tools/n4_lab.py show TVI-HN-EDGE01 "show ip nat translations" --save wan/T07_nat
    python3 lab/tools/n4_lab.py save TVI-HQ-DIST01  # write memory, sau khi test đạt

Mật khẩu GNS3 API hỏi lúc chạy, không lưu và không in. Script không đăng nhập Linux,
không tự write memory và không sửa tests/test-matrix.csv.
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
        # GNS3's Telnet proxy waits for ECHO/SGA/BINARY negotiation before
        # reliably forwarding console input. Stripping IAC on reads alone
        # leaves commands buffered until another Telnet client connects.
        self.sock.sendall(b"\xff\xfd\x01\xff\xfd\x03\xff\xfd\x00\xff\xfb\x00")
        self.log(f"\n===== {datetime.now():%Y-%m-%d %H:%M:%S} {name} =====\n")
        out = self.read(45, wake=True)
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
            if re.search(r"\([^\n)]*\)#$", self.prompt.search(out)[0].strip()):
                self.run("end")
            # The proxy replays console history on reconnect. A unique,
            # read-only command is a barrier against old command echoes.
            marker = "TVI" + str(time.time_ns())[-12:]
            self.sock.sendall(f"show clock | include {marker}\r\n".encode())
            synced = self.read(40, expected=marker)
            actual = self.prompt.search(synced)
            if not actual or actual[1] != name or actual[2] != "#" or marker not in synced:
                self.sock.close()
                raise RuntimeError(f"{name}: chưa đồng bộ được console EXEC; chưa gửi cấu hình.")
            self.run("terminal length 0")
            self.run("terminal width 512")
        else:
            marker = "TVI" + str(time.time_ns())[-12:]
            self.sock.sendall(f"echo {marker}\r\n".encode())
            synced = self.read(20, expected=marker)
            if marker not in synced or not self.prompt.search(synced):
                self.sock.close()
                raise RuntimeError(f"{name}: chưa đồng bộ được console VPCS.")

    def read(self, timeout, wake=False, expected=None):
        """Đọc tới khi thấy dấu nhắc và console im lặng; log xen vào thì gõ Enter để lấy lại dấu nhắc."""
        buf, start, last = b"", time.monotonic(), time.monotonic()
        if wake:
            self.sock.sendall(b"\r\n")
        while True:
            if time.monotonic() - start > timeout:
                text = self.clean(buf) + "\n[hết thời gian chờ]\n"
                self.log(text)
                return text
            try:
                chunk = self.sock.recv(65536)
                if not chunk:
                    raise RuntimeError(f"{self.name}: console bị đóng.")
                buf, last = buf + chunk, time.monotonic()
                continue
            except socket.timeout:
                pass
            text = self.clean(buf)
            if self.prompt.search(text) and (expected is None or expected in text):
                self.log(text)
                return text
            now = time.monotonic()
            if now - start > timeout:
                text += "\n[hết thời gian chờ]\n"
                self.log(text)
                return text
            if not self.vpcs and buf and now - last > 4:
                self.sock.sendall(b"\r\n")
                last = now

    @staticmethod
    def clean(raw):
        raw = re.sub(rb"\xff[\xfb-\xfe].|\xff\xfa.*?\xff\xf0", b"", raw, flags=re.S)
        text = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", raw.decode("utf-8", "replace"))
        return text.replace("\r", "").replace("\x00", "")

    def run(self, command, timeout=30):
        self.sock.sendall(command.encode() + b"\r\n")
        # A booting console may still have queued prompts from earlier Enter
        # keys. Do not mistake one of them for completion of this command.
        out = self.read(timeout, expected=command.strip()[:24])
        if "[hết thời gian chờ]" in out:
            raise RuntimeError(f"{self.name}: lệnh console chưa hoàn tất; dừng trước lệnh tiếp theo.")
        return out

    def close(self):
        self.sock.close()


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


def start(g, groups):
    want = [f"TVI-{s.upper()}-{n}" for s in groups if s != "wan" for n in SITE_NODES]
    want += list(WAN_NODES) if "wan" in groups else []
    todo = [n for n in want if n in g.nodes and g.nodes[n]["status"] != "started"]
    print("Không có trong project:", ", ".join(n for n in want if n not in g.nodes) or "không")
    if not todo:
        return print("Mọi node cần dùng đã bật.")
    confirm("Sẽ bật: " + ", ".join(todo) + ". Host chỉ có 16 GB RAM và dùng chung.")
    for n in todo:
        g.call(f"{g.path}/nodes/{g.nodes[n]['node_id']}/start", {})
        print("đã bật", n, flush=True)
        if g.nodes[n]["node_type"] == "qemu":
            time.sleep(15)
    print("Chờ 3–5 phút cho switch boot xong rồi mới push.")


def push(g, name, step, only, vty):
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
    confirm(f"{name}: nạp {step}, {len(todo)} khối, {sum(map(len, todo))} dòng.")
    # running-config đầy đủ chứa hash mật khẩu: để trong automation/backups (đã .gitignore).
    stamp = f"{datetime.now():%Y%m%dT%H%M%S}"
    backup = ROOT / f"automation/backups/n4/{name}_{stamp}_before_{step}.cfg"
    c = g.console(name, recorder(evidence(f"security/push_{name}_{step}")))
    # Raw config can contain secrets outside the recorder's redaction patterns.
    old_log = c.log
    c.log = lambda text: None
    try:
        running = c.run("show running-config", 90)
    finally:
        c.log = old_log
    if not re.search(r"^end$", running, re.M):
        sys.exit("Không lấy được running-config đầy đủ; chưa nạp gì.")
    backup.parent.mkdir(parents=True, exist_ok=True)
    with open(backup, "x", encoding="utf-8", opener=lambda path, flags: os.open(path, flags, 0o600)) as stream:
        stream.write(running)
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
    if "DIST" in name:
        print(c.run("show standby brief"))
        print(c.run("show vrrp brief"))
    elif step != "prepare":
        print(c.run("show crypto ikev2 sa"))
        print(c.run("show bgp ipv4 unicast summary"))
    c.close()
    print(f"Xong {name} {step}; CHƯA write memory. Bản trước khi nạp: {backup.relative_to(ROOT)}")


def reachable(out):
    # VPCS IPv6 replies omit "bytes from". A leading * marks an ICMP error.
    if re.search(r"^[ \t]*[0-9a-f:]+:[0-9a-f:]+ icmp6_seq=\d+ ttl=\d+ time=", out, re.I | re.M):
        return True
    return bool(re.search(r"bytes from|^Connect\s+\d+@\S+ seq=\d+ ttl=", out, re.M))


def has_dhcp_lease(out):
    """A static address is not proof of a lease from an approved HQ server."""
    address = re.search(r"IP/MASK\s*:\s*(\d\S+)/", out)
    server = re.search(r"DHCP SERVER\s*:\s*(\d+\.\d+\.\d+\.\d+)", out)
    return bool(address and address[1] != "0.0.0.0" and server
                and server[1] in {"10.10.2.11", "10.10.2.12"})


def deny_hits(out):
    """Keep per-rule counters, including specific denies before the final deny."""
    hits = {}
    acl = None
    for line in out.splitlines():
        line = line.strip()
        header = re.match(r"^(?:Extended IP|Standard IP|IPv6) access list (\S+)", line)
        if header:
            acl = header[1]
            continue
        if not acl or not acl.startswith("TVI-"):
            continue
        rule = re.match(r"(?:(\d+)\s+)?deny\s+(.+)", line)
        if not rule:
            continue
        seq = re.search(r"\bsequence (\d+)$", line)
        key = rule[1] or (seq[1] if seq else rule[2].split(" (")[0])
        count = re.search(r"\((\d+) match(?:es)?\)", line)
        hits[f"{acl}#{key}"] = int(count[1]) if count else 0
    return hits


def t08(g, site, wan):
    path = evidence(f"security/T08_{site}")
    log = recorder(path)
    node = lambda n: f"TVI-{site}-{n}"
    octet = {"HQ": 10, "HN": 20, "DN": 30}[site]
    results = []

    def check(title, out, want, source_ready=True):
        if not source_ready:
            results.append((title + " [thiếu địa chỉ nguồn hợp lệ]", True, False))
            print("BLOCKED " + title + ": thiếu địa chỉ nguồn hợp lệ", flush=True)
            return
        got = reachable(out)
        results.append((title, want, got))
        print(("ĐẠT " if got == want else "SAI ") + f"{title}: {'thông' if got else 'không thông'}", flush=True)

    def routers(when):
        hits = {}
        for d in ("DIST01", "DIST02"):
            c = g.console(node(d), log)
            c.run("show standby brief"); c.run("show vrrp brief")
            # Preserve ACL headers and per-rule deny counters without replaying
            # every permit on a serial console. Positive flows are tested below.
            hits[d] = deny_hits(c.run("show ip access-lists | include access list|deny", 60)
                                + "\n" + c.run("show ipv6 access-list | include access list|deny", 60))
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
        current = c.run("show ip")
        # VPCS cannot renew a lease it has never obtained after boot.
        c.run("ip dhcp -r" if has_dhcp_lease(current) else "ip dhcp", 40)
        status = c.run("show ip")
        m = re.search(r"IP/MASK\s*:\s*(\d\S+)/", status)
        ip4[n] = m[1] if m and m[1] != "0.0.0.0" else None
        c.run("ip auto", 15)
        m = re.search(r"GLOBAL SCOPE\s*:\s*([0-9a-f:]+)/", c.run("show ipv6"), re.I)
        ip6[n] = m[1] if m else None
        results.append((f"{n} nhận DHCP", True, has_dhcp_lease(status)))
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
        check(f"{n} ping SRV01", out, False, bool(ip4.get(n)))
        if ip4.get("PC10"):
            check(f"{n} ping PC10", ping(n, ip4["PC10"]), False, bool(ip4.get(n)))
        check(f"{n} SSH {mgmt4}", ping(n, mgmt4, "-P 6 -p 22"), False, bool(ip4.get(n)))
        if ip6.get("PC10"):
            check(f"{n} ping IPv6 PC10", ping(n, ip6["PC10"]), False)
        check(f"{n} ping IPv6 quản trị", ping(n, mgmt6), False)
        if wan:
            check(f"{n} web Internet", ping(n, "203.0.113.20", "-P 6 -p 80"), n == "PC40", bool(ip4.get(n)))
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
    return {"traffic_checks_passed": wrong == 0, "passed": len(results) - wrong,
            "total": len(results), "evidence": str(path.relative_to(ROOT)),
            "client_ipv4": ip4, "client_ipv6": ip6,
            "deny_before": before, "deny_after": after}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default="N2-dev")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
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
