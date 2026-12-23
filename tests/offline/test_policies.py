"""Evaluate generated IOS rules in first-match order."""
import ipaddress as ipa
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "configurations/generators"))
import generate_policies  # noqa: E402

N4 = ROOT / "configurations/policies"
NAMES = {"bootps": 67, "bootpc": 68, "bgp": 179, "isakmp": 500, "non500-isakmp": 4500}


def parse(host, name):
    text = next(N4.glob(f"*/{host}_1_prepare.cfg")).read_text()
    body = re.search(rf"^(?:ip access-list extended|ipv6 access-list) {name}\n((?: .*\n)+)", text, re.M).group(1)
    return [line.split() for line in body.splitlines() if not line.startswith(" remark")]


def take_addr(tok):
    t = tok.pop(0)
    if t == "any":
        return None
    if t == "host":
        return ipa.ip_network(tok.pop(0))
    return ipa.ip_network(t if "/" in t else f"{t}/{tok.pop(0)}")


def take_port(tok):
    if not tok or tok[0] not in ("eq", "range"):
        return None
    count = 1 if tok.pop(0) == "eq" else 2
    ports = [int(NAMES.get(t, t)) for t in tok[:count]]
    del tok[:count]
    return range(ports[0], ports[-1] + 1)


def verdict(acl, proto, src, dst, sport=40000, dport=0, icmp=None):
    for ace in acl:
        tok = list(ace)
        if tok[0] == "evaluate":
            continue
        action, p = tok.pop(0), tok.pop(0)
        a, sp = take_addr(tok), take_port(tok)
        b, dp = take_addr(tok), take_port(tok)
        if p not in ("ip", "ipv6") and p != proto:
            continue
        if a and ipa.ip_address(src) not in a or b and ipa.ip_address(dst) not in b:
            continue
        if sp and sport not in sp or dp and dport not in dp:
            continue
        if p == "icmp" and tok and tok[0] != "reflect" and tok[0] != icmp:
            continue
        return action
    return "deny"


S1, S2, S61 = "10.10.2.11", "10.10.2.12", "2001:db8:10:70::11"
WEB, WEB6 = "203.0.113.20", "2001:db8:a:100::20"


class SviPolicy(unittest.TestCase):
    """Evaluate source zone, protocol, destination, service and expected decision."""
    def test_dhcp_reply_via_peer_dist(self):
        d = generate_policies.Design(generate_policies.load()[0])
        for site in generate_policies.SITES:
            for zone, vlans in generate_policies.ZONES.items():
                acl = parse(f"TVI-{site}-DIST01", f"TVI-{zone}-IN-V4")
                reply_rules = [ace for ace in acl if len(ace) > 6 and ace[1:3] == ["udp", "host"]
                               and ace[3] in (S1, S2) and ace[4:6] == ["eq", "bootps"]]
                for vlan in d.vlans(site, vlans):
                    net = ipa.ip_network(d.vlan[(site, vlan)]["ipv4_subnet"])
                    for server in (S1, S2):
                        for number in (2, 3):
                            self.assertEqual(verdict(acl, "udp", server, str(net[number]), 67, 67), "permit")
                        self.assertEqual(verdict(acl, "udp", server, str(net[21]), 67, 68), "permit")
                    self.assertEqual(verdict(reply_rules, "udp", str(net[21]), str(net[2]), 67, 67), "deny")
                    self.assertEqual(verdict(reply_rules, "udp", S1, str(net[21]), 66, 68), "deny")
                    if zone in ("GUEST", "IOT"):
                        self.assertEqual(verdict(acl, "udp", str(net[21]), str(net[2]), 67, 67), "deny")

    V4 = [
        ("GUEST", "udp", S1, 53, "permit"), ("GUEST", "tcp", S2, 53, "permit"),
        ("GUEST", "udp", S1, 123, "deny"), ("GUEST", "tcp", S1, 22, "deny"), ("GUEST", "icmp", S1, "echo", "deny"),
        ("GUEST", "icmp", "10.10.20.21", "echo", "deny"), ("GUEST", "tcp", "10.10.1.2", 22, "deny"),
        ("GUEST", "tcp", "10.10.16.2", 22, "deny"), ("GUEST", "icmp", "10.20.64.11", "echo", "deny"),
        ("GUEST", "tcp", WEB, 80, "permit"), ("GUEST", "tcp", WEB, 443, "permit"), ("GUEST", "icmp", WEB, "echo", "permit"),
        ("GUEST", "tcp", WEB, 22, "deny"), ("GUEST", "tcp", "10.10.204.11", 443, "deny"),
        ("IOT", "udp", S1, 53, "permit"), ("IOT", "udp", S2, 123, "permit"), ("IOT", "tcp", WEB, 443, "deny"),
        ("IOT", "icmp", "10.10.20.21", "echo", "deny"), ("IOT", "tcp", "10.10.1.11", 22, "deny"),
        ("CORP", "icmp", "10.20.8.21", "echo", "permit"), ("CORP", "tcp", "10.10.1.2", 22, "deny"),
        ("CORP", "icmp", "10.10.1.2", "echo", "deny"), ("CORP", "icmp", S1, "echo", "permit"),
        ("CORP", "icmp", "10.10.0.3", "echo", "permit"), ("CORP", "icmp", "10.10.64.21", "echo", "deny"),
        ("CORP", "icmp", "10.10.204.11", "echo", "permit"), ("CORP", "tcp", WEB, 443, "permit"),
        ("VOICE", "udp", "10.20.4.21", 16384, "permit"), ("VOICE", "udp", "10.10.20.21", 16384, "deny"),
        ("VOICE", "udp", S1, 53, "permit"), ("VOICE", "tcp", WEB, 443, "deny"),
        *[(z, "icmp", "10.10.1.20", "echo-reply", "permit") for z in ("CORP", "GUEST", "IOT", "VOICE")],
    ]
    V6 = [
        ("GUEST", "udp", S61, 53, "permit"), ("GUEST", "icmp", "2001:db8:10:10::21", "echo-request", "deny"),
        ("GUEST", "tcp", "2001:db8:20:99::2", 22, "deny"), ("GUEST", "tcp", WEB6, 443, "permit"),
        ("GUEST", "tcp", "2001:db8:10:40::2", 22, "deny"),
        ("IOT", "udp", S61, 123, "permit"), ("IOT", "tcp", WEB6, 443, "deny"), ("IOT", "icmp", "2001:db8:10:10::21", "echo-request", "deny"),
        ("CORP", "tcp", "2001:db8:10:99::2", 22, "deny"), ("CORP", "icmp", "2001:db8:20:20::21", "echo-request", "permit"),
        ("VOICE", "udp", "2001:db8:30:60::21", 16384, "permit"),
        *[(z, "icmp", "ff02::1:ff00:1", "nd-ns", "permit") for z in ("CORP", "GUEST", "IOT", "VOICE")],
        *[(z, "icmp", "ff02::1", "router-advertisement", "deny") for z in ("CORP", "GUEST", "IOT", "VOICE")],
    ]

    def each_dist(self):
        for site in generate_policies.SITES:
            for no in (1, 2):
                yield f"TVI-{site}-DIST0{no}"

    def test_matrix_all_dist(self):
        for host in self.each_dist():
            for family, cases, src in ((4, self.V4, "192.0.2.99"), (6, self.V6, "2001:db8:f::99")):
                for zone, proto, dst, what, want in cases:
                    kw = {"icmp": what} if proto == "icmp" else {"dport": what}
                    with self.subTest(host=host, zone=zone, dst=dst, what=what):
                        got = verdict(parse(host, f"TVI-{zone}-IN-V{family}"), proto, src, dst, **kw)
                        self.assertEqual(got, want)

    def test_dhcp_and_fhrp_survive(self):
        plan = generate_policies.Design(generate_policies.load()[0])
        for host in self.each_dist():
            site = host.split("-")[1]
            for zone, ids in generate_policies.ZONES.items():
                a4, a6 = parse(host, f"TVI-{zone}-IN-V4"), parse(host, f"TVI-{zone}-IN-V6")
                self.assertEqual(verdict(a4, "udp", "0.0.0.0", "255.255.255.255", 68, 67), "permit")
                self.assertEqual(verdict(a4, "udp", "10.1.1.1", S2, 68, 67), "permit")
                self.assertEqual(verdict(a6, "udp", "fe80::9", "ff02::1:2", 546, 547), "permit")
                for v in plan.vlans(site, ids):
                    for n in (1, 2):
                        peer = plan.ip(f"TVI-{site}-DIST0{n}", f"Vlan{v}")
                        self.assertEqual(verdict(a4, "udp", peer, "224.0.0.102", 1985, 1985), "permit")
                        self.assertEqual(verdict(a6, "112", f"fe80::{n + 1}", "ff02::12"), "permit")

    def test_every_client_vlan_is_bound(self):
        for host in self.each_dist():
            startup = next((ROOT / "configurations/devices").glob(f"*/{host}_startup.cfg"), None)
            if startup is None:
                self.skipTest("missing startup fixture")
            want = set(re.findall(r"^interface (Vlan\d+)", startup.read_text(), re.M)) - {"Vlan70", "Vlan99"}
            text = next(N4.glob(f"*/{host}_2_apply.cfg")).read_text()
            got = re.findall(r"^interface (Vlan\d+)\n ip access-group \S+ in\n ipv6 traffic-filter \S+ in$", text, re.M)
            self.assertEqual(set(got), want)


class Edge(unittest.TestCase):
    def test_outbound_wan_control_survives_filter(self):
        design = generate_policies.Design(generate_policies.load()[0])
        for site in generate_policies.SITES:
            for no in (1, 2):
                host = f"TVI-{site}-EDGE0{no}"
                me4 = design.ip(host, "Gi0/0")
                me6 = design.ip(host, "Gi0/0", 6)
                isp6 = me6.rsplit("::", 1)[0] + "::1"
                a4 = parse(host, "TVI-WAN-OUT-V4")
                peers = ("HN", "DN") if site == "HQ" else ("HQ",)
                for peer in peers:
                    ip = design.ip(f"TVI-{peer}-EDGE0{no}", "Gi0/0")
                    self.assertEqual(verdict(a4, "esp", me4, ip), "permit")
                self.assertEqual(verdict(a4, "esp", me4, WEB), "deny")
                a6 = parse(host, "TVI-WAN-OUT-V6")
                for sport, dport in ((179, 40000), (40000, 179)):
                    self.assertEqual(verdict(a6, "tcp", me6, isp6, sport, dport), "permit")
                self.assertEqual(verdict(a6, "tcp", me6, WEB6, 40000, 179), "deny")

    def test_nat_scope(self):
        acl = parse("TVI-HN-EDGE01", "TVI-NAT-INSIDE")
        for src, dst, want in (("10.20.14.21", WEB, "permit"), ("10.20.12.21", WEB, "permit"),
                               ("10.20.14.21", S1, "deny"), ("10.20.64.21", WEB, "deny"), ("10.20.1.11", WEB, "deny")):
            self.assertEqual(verdict(acl, "tcp", src, dst), want, (src, dst))

    def test_wan_in(self):
        acl = parse("TVI-HQ-EDGE01", "TVI-WAN-IN-V4")
        me = "192.0.2.2"
        for peer in ("192.0.2.6", "192.0.2.10"):
            self.assertEqual(verdict(acl, "udp", peer, me, 500, 500), "permit")
            self.assertEqual(verdict(acl, "esp", peer, me), "permit")
        self.assertEqual(verdict(acl, "tcp", "192.0.2.1", me, 179, 30000), "permit")
        self.assertEqual(verdict(acl, "tcp", "192.0.2.1", me, 30000, 179), "permit")
        for proto, src, port in (("tcp", WEB, 22), ("udp", WEB, 500), ("tcp", "192.0.2.6", 179), ("esp", WEB, 0)):
            self.assertEqual(verdict(acl, proto, src, me, dport=port), "deny")
        v6 = parse("TVI-HQ-EDGE01", "TVI-WAN-IN-V6")
        self.assertEqual(verdict(v6, "tcp", WEB6, "2001:db8:10:10::21", dport=22), "deny")

    def test_matches_member3_addresses(self):
        for site, (folder, _) in generate_policies.SITES.items():
            for no in (1, 2):
                path = ROOT / f"configurations/intended/{folder}/TVI-{site}-EDGE0{no}_intended.cfg"
                if not path.exists():
                    self.skipTest("missing WAN fixture")
                theirs, acl = path.read_text(), parse(f"TVI-{site}-EDGE0{no}", "TVI-WAN-IN-V4")
                wan = re.search(r"interface GigabitEthernet0/0\n.*\n ip address (\S+)", theirs).group(1)
                for peer in re.findall(r"tunnel destination (\S+)", theirs):
                    self.assertEqual(verdict(acl, "esp", peer, wan), "permit")
                isp = re.search(r"neighbor (\d\S+) description eBGP TVI-ISP", theirs).group(1)
                self.assertEqual(verdict(acl, "tcp", isp, wan, 179, 30000), "permit")


class Files(unittest.TestCase):
    def test_repo_is_current(self):
        for name, text in generate_policies.build().items():
            self.assertEqual(((N4.parent / "services" if name.startswith("srv") else N4) / name).read_text(), text, name)

    def test_kea_pair_is_identical(self):
        a, b = (json.loads((N4.parent / "services" / f"srv0{i}/etc/kea/kea-dhcp4.conf").read_text())["Dhcp4"] for i in (1, 2))
        self.assertEqual(a["subnet4"], b["subnet4"])
        self.assertEqual(len(a["subnet4"]), 25)
        for s in a["subnet4"]:
            lo, hi = (ipa.ip_address(x) for x in s["pools"][0]["pool"].split(" - "))
            net = ipa.ip_network(s["subnet"])
            self.assertTrue(lo in net and hi in net and lo > net[20] and hi < net.broadcast_address)

    def test_no_secret_in_repo(self):
        for p in N4.rglob("*"):
            if p.is_file():
                self.assertNotRegex(p.read_text(), r'(?i)"password"|secret "|pre-shared-key [^<]', p)


if __name__ == "__main__":
    unittest.main()
