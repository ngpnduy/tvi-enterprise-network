#!/usr/bin/env python3
"""Sinh cấu hình Người 4: relay, ACL, NAT, QoS và dịch vụ HA (SRV01/SRV02).

Địa chỉ lấy từ design/ip-plan.csv; luật ACL tại SVI lấy từ design/access-policy.csv
theo đúng thứ tự dòng. Sửa hai file đó rồi chạy lại, không sửa tay configurations/n4/.

    python3 configurations/generator/gen_n4.py                  # ghi file
    python3 configurations/generator/gen_n4.py --check          # file trong repo có khớp không
    python3 configurations/generator/gen_n4.py --bundle srv01   # đoạn dán vào console Linux
"""
from __future__ import annotations

import argparse
import base64
import csv
import gzip
import io
import ipaddress as ipa
import json
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "configurations" / "n4"
SITES = {"HQ": ("hq", 10), "HN": ("hanoi", 20), "DN": ("danang", 30)}
CORP, GUEST, VOICE, IOT = (10, 20, 30), (40,), (60,), (50, 150, 151, 152)
ZONES = {"GUEST": GUEST, "IOT": IOT, "VOICE": VOICE, "CORP": CORP}   # thứ tự gắn ACL: ít rủi ro trước
NTP_ZONES = ("CORP", "IOT", "VOICE")
SERVERS = ("TVI-HQ-SRV01", "TVI-HQ-SRV02")
DOMAIN = "lab.tvi.test"
INET4, INET6 = "203.0.113.16/28", "2001:db8:a:100::/64"
DC4, DC6 = ["10.10.204.0/22"], ["2001:db8:10:d110::/64", "2001:db8:10:d120::/64"]
# .11-.20 của mỗi subnet chừa cho máy thử đặt IP tĩnh (PC10 đang dùng .11).

SHAPE_BPS = 2_000_000        # nút thắt nhân tạo của lab, không phải băng thông thuê thật
VOICE_PCT, VIDEO_PCT, CONTROL_PCT = 20, 35, 5
VOICE_BURST_BYTES = 50_000   # 1 s at the 400 kbps LLQ allowance; tolerate VM scheduling batches
VOICE_PORTS, VIDEO_PORTS = (16384, 32767), (5004, 5005)


def load():
    with (ROOT / "design/ip-plan.csv").open(encoding="utf-8", newline="") as f:
        plan = list(csv.DictReader(f))
    with (ROOT / "design/access-policy.csv").open(encoding="utf-8", newline="") as f:
        return plan, list(csv.DictReader(f))


class Design:
    def __init__(self, plan):
        self.vlan, self.dev = {}, {}
        for r in plan:
            if r["device"] and r["device_ipv4"] not in ("", "-"):
                self.dev[(r["device"], r["interface"])] = r
            if r["site"] in SITES and r["vlan_id"].isdigit() and r["ipv4_subnet"] != "-":
                self.vlan.setdefault((r["site"], int(r["vlan_id"])), r)
        self.srv4 = [self.ip(s, "eth0") for s in SERVERS]
        self.srv6 = [self.ip(s, "eth0", 6) for s in SERVERS]

    def ip(self, device, interface, family=4):
        return self.dev[(device, interface)][f"device_ipv{family}"].split("/")[0]

    def vlans(self, site, ids):
        return [v for v in ids if (site, v) in self.vlan]

    def nets(self, ids, family=4, sites=SITES):
        key = "ipv4_subnet" if family == 4 else "ipv6_prefix"
        return [self.vlan[(s, v)][key] for s in sites for v in ids if (s, v) in self.vlan]

    def mgmt(self, family=4):
        return self.nets((99,), family)

    def loopbacks(self, family=4):
        return [f"10.{o}.0.0/27" if family == 4 else f"2001:db8:{o}:ffff::/64" for _, o in SITES.values()]


# ---------------------------------------------------------------- ACL helpers
def spec(net, family):
    """Biểu diễn một host/prefix theo cú pháp ACL của IOS."""
    if net == "any":
        return "any"
    n = ipa.ip_network(net)
    if family == 6:
        text = str(n.network_address).upper()
        return f"host {text}" if n.prefixlen == 128 else f"{text}/{n.prefixlen}"
    return f"host {n.network_address}" if n.prefixlen == 32 else f"{n.network_address} {n.hostmask}"


ICMP4 = {"0": "echo-reply", "3": "unreachable", "8": "echo", "11": "time-exceeded", "12": "parameter-problem"}
ICMP6 = {"1": "unreachable", "2": "packet-too-big", "3": "time-exceeded", "4": "parameter-problem",
         "128": "echo-request", "129": "echo-reply", "133": "router-solicitation", "135": "nd-ns", "136": "nd-na"}


def svi_acl(d, policy, zone, site, family):
    """ACL inbound tại SVI client: các dòng policy có nguồn là zone này."""
    groups = {zone, "ALL_LAB_ZONES", "DHCP_CLIENTS", "LAB_TRAFFIC_PATH", "SAME_LINK_CLIENTS",
              "SAME_LINK_ENDPOINTS", "LOCAL_FHRP_PEERS"}
    if family == 4:
        groups.add("HQ_DHCP_SERVERS")
    if zone in NTP_ZONES:
        groups.add("NTP_CLIENTS")
    servers = [f"{x}/{32 if family == 4 else 128}" for x in (d.srv4 if family == 4 else d.srv6)]
    internal = ["10.0.0.0/8"] if family == 4 else [f"2001:db8:{x}::/48" for x in ("10", "20", "30", "ff")]
    dest = {
        "HQ_DNS_SERVERS": servers, "HQ_NTP_SERVERS": servers, "HQ_DHCP_SERVERS": servers,
        "HQ_SERVICE_NODES": servers, "LOCAL_DHCP_RELAY": ["255.255.255.255/32"],
        "LOCAL_DHCPV6_SERVER": ["ff02::1:2/128"], "MANAGEMENT": d.mgmt(family),
        "NETWORK_LOOPBACKS": d.loopbacks(family), "ENTERPRISE_INTERNAL": internal,
        "INTERNET_SIMULATION": [INET4 if family == 4 else INET6],
        "DC_TENANT": DC4 if family == 4 else DC6, "CORP": d.nets(CORP, family), "VOICE": d.nets(VOICE, family),
        "LAB_ENDPOINTS": ["any"], "LOCAL_IPV6_GATEWAYS": ["any"], "SAME_LINK_ENDPOINTS": ["any"],
        "ALL_DESTINATIONS": ["any"],
    }
    out = []
    for r in policy:
        if r["source_zone"] not in groups or int(r["ip_family"]) != family:
            continue
        act = "permit" if r["action"] == "ALLOW" else "deny"
        lines = []
        if r["source_zone"] == "HQ_DHCP_SERVERS":
            # ECMP can deliver the server reply through the other DIST. It
            # then enters this client SVI before reaching the local relay or
            # client; it is not always an unfiltered router-originated packet.
            if r["destination_zone"] == "SITE_DHCP_RELAYS":
                targets = [str(ipa.ip_network(d.vlan[(site, v)]["ipv4_subnet"])[n]) + "/32"
                           for v in d.vlans(site, ZONES[zone]) for n in (2, 3)]
                port = "bootps"
            elif r["destination_zone"] == "DHCP_CLIENTS":
                targets = d.nets(ZONES[zone], 4, {site: 1})
                port = "bootpc"
            else:
                raise ValueError("Unsupported DHCP server reply destination")
            lines = [f"{act} udp host {server} eq bootps {spec(target, 4)} eq {port}"
                     for server in d.srv4 for target in targets]
        elif r["source_zone"] == "LOCAL_FHRP_PEERS":
            if family == 6:
                lines = [f"permit 112 host FE80::{n} host FF02::12" for n in (2, 3)]
            else:   # .2 và .3 cùng nằm trong một cặp /31
                lines = [f"permit udp {spec(str(ipa.ip_network(d.vlan[(site, v)]['ipv4_subnet'])[2]) + '/31', 4)}"
                         " host 224.0.0.102 eq 1985" for v in d.vlans(site, ZONES[zone])]
        else:
            if r["destination_zone"] not in dest:
                raise SystemExit(f"{r['policy_id']}: chưa định nghĩa zone {r['destination_zone']}")
            for net in dest[r["destination_zone"]]:
                to = spec(net, family)
                if r["protocol"] == "ip":
                    lines.append(f"{act} {'ip' if family == 4 else 'ipv6'} any {to}")
                elif r["protocol"] in ("icmp", "icmpv6"):
                    names = ICMP4 if family == 4 else ICMP6
                    lines += [f"{act} icmp any {to} {names[t]}" for t in r["destination_port"][5:].split(";")]
                else:
                    src = {"67": " eq bootpc", "547": " eq 546"}.get(r["destination_port"], "")
                    lines += [f"{act} {r['protocol']} any{src} {to} eq {'bootps' if p == '67' else p}"
                              for p in r["destination_port"].split(";")]
        out += [f" remark {r['policy_id']} {r['source_zone']} to {r['destination_zone']}"] + [" " + x for x in lines]
    return out


def acl_block(name, family, body):
    kind = "ip access-list extended" if family == 4 else "ipv6 access-list"
    return [f"no {kind} {name}", f"{kind} {name}", *body, "!"]


def header(host, what, *notes):
    return ["! " + "=" * 70, f"! {host} - {what} (Nguoi 4)",
            "! Sinh boi configurations/generator/gen_n4.py - khong sua tay",
            "! DRAFT: chua nap tren thiet bi. Doc configurations/n4/README.md truoc khi dan.",
            *[f"! {n}" for n in notes], "! " + "=" * 70]


def vty(d):
    return (["no ip access-list standard TVI-VTY-V4", "ip access-list standard TVI-VTY-V4"]
            + [f" permit {spec(n, 4)}" for n in d.mgmt()] + [" deny any log", "!"]
            + acl_block("TVI-VTY-V6", 6, [f" permit tcp {spec(n, 6)} any eq 22" for n in d.mgmt(6)]
                        + [" deny ipv6 any any log"]))


VTY_APPLY = ["line vty 0 4", " access-class TVI-VTY-V4 in", " ipv6 access-class TVI-VTY-V6 in", "!"]
VTY_REMOVE = ["line vty 0 4", " no access-class TVI-VTY-V4 in", " no ipv6 access-class TVI-VTY-V6 in", "!"]


# ---------------------------------------------------------------- DIST
def dist_files(d, policy, site, no):
    host = f"TVI-{site}-DIST0{no}"
    prep = header(host, "BUOC 1: ACL, relay, DNS IPv6", "Chua gan ACL vao SVI; buoc 2 moi bat dau loc.")
    prep += ["ipv6 dhcp pool TVI-V6-DNS", *[f" dns-server {x.upper()}" for x in d.srv6],
             f" domain-name {DOMAIN}", "!"]
    apply_ = header(host, "BUOC 2: gan ACL", "Lam tung khoi VLAN, kiem tra xong moi sang khoi sau.",
                    "VTY nam cuoi: xac nhan IP quan tri dang dung thuoc VLAN 99 truoc (show users).")
    back = header(host, "ROLLBACK buoc 2 va buoc 1")
    for zone, ids in ZONES.items():
        for family in (4, 6):
            prep += acl_block(f"TVI-{zone}-IN-V{family}", family, svi_acl(d, policy, zone, site, family))
        for v in d.vlans(site, ids):
            prep += [f"interface Vlan{v}", *[f" ip helper-address {x}" for x in d.srv4],
                     " ipv6 nd other-config-flag", " ipv6 dhcp server TVI-V6-DNS", "!"]
            apply_ += [f"interface Vlan{v}", f" ip access-group TVI-{zone}-IN-V4 in",
                       f" ipv6 traffic-filter TVI-{zone}-IN-V6 in", "!"]
            back += [f"interface Vlan{v}", f" no ip access-group TVI-{zone}-IN-V4 in",
                     f" no ipv6 traffic-filter TVI-{zone}-IN-V6 in",
                     # VLAN 10 đã có helper .11 trước gói này
                     *[f" no ip helper-address {x}" for x in d.srv4[1 if v == 10 else 0:]],
                     " no ipv6 nd other-config-flag", " no ipv6 dhcp server TVI-V6-DNS", "!"]
    back += VTY_REMOVE + ["no ipv6 dhcp pool TVI-V6-DNS"]
    for zone in ZONES:
        back += [f"no ip access-list extended TVI-{zone}-IN-V4", f"no ipv6 access-list TVI-{zone}-IN-V6"]
    back += ["no ip access-list standard TVI-VTY-V4", "no ipv6 access-list TVI-VTY-V6"]
    return host, prep + vty(d), apply_ + VTY_APPLY, back


# ---------------------------------------------------------------- EDGE
def edge_files(d, site, no):
    host, octet = f"TVI-{site}-EDGE0{no}", SITES[site][1]
    wan4, wan6 = d.ip(host, "Gi0/0"), d.ip(host, "Gi0/0", 6).upper()
    isp4 = str(ipa.ip_address(wan4) - 1)
    isp6 = wan6.rsplit("::", 1)[0] + "::1"
    peers = [d.ip(f"TVI-{s}-EDGE0{no}", "Gi0/0") for s in (("HN", "DN") if site == "HQ" else ("HQ",))]
    users = CORP + GUEST
    own = {site: 1}
    n4 = d.nets(users, 4, own)
    n6 = d.nets(users, 6, own)
    voice4, voice6 = d.nets(VOICE, 4, own), d.nets(VOICE, 6, own)
    video4, video6 = d.nets(CORP + VOICE, 4, own), d.nets(CORP + VOICE, 6, own)

    prep = header(host, "BUOC 1: NAT, ACL WAN, QoS", "Chua gan vao interface; buoc 2 moi co tac dung.")
    prep += ["! ---- NAT/PAT: chi CORP va GUEST ra Internet; dich noi bo 10/8 khong NAT ----"]
    prep += acl_block("TVI-NAT-INSIDE", 4, [f" deny ip 10.{octet}.0.0 0.0.255.255 10.0.0.0 0.255.255.255"]
                      + [f" permit ip {spec(n, 4)} any" for n in n4])
    prep += ["! ---- ACL WAN: cho tunnel/BGP cua Nguoi 3, con lai chi nhan phan hoi ----",
             "ip reflexive-list timeout 300"]
    prep += acl_block("TVI-WAN-OUT-V4", 4,
                      [" remark Sau NAT nguon phai la IP WAN; goi 10/8 chua NAT bi bo"]
                      + [f" permit esp host {wan4} host {p}" for p in peers]
                      + [f" permit {p} host {wan4} any reflect TVI-RFLX-V4" for p in ("tcp", "udp", "icmp")]
                      + [" deny ip any any"])
    body = []
    for p in peers:
        body += [f" permit udp host {p} host {wan4} eq isakmp", f" permit udp host {p} host {wan4} eq non500-isakmp",
                 f" permit esp host {p} host {wan4}", f" permit icmp host {p} host {wan4} echo"]
    body += [f" permit tcp host {isp4} host {wan4} eq bgp", f" permit tcp host {isp4} eq bgp host {wan4}",
             f" permit icmp host {isp4} host {wan4} echo",
             *[f" permit icmp any host {wan4} {t}" for t in ("echo-reply", "unreachable", "time-exceeded")],
             " evaluate TVI-RFLX-V4", " deny ip any any"]
    prep += acl_block("TVI-WAN-IN-V4", 4, body)
    prep += acl_block("TVI-WAN-OUT-V6", 6,
                      [f" permit tcp host {wan6} host {isp6} eq bgp",
                       f" permit tcp host {wan6} eq bgp host {isp6}"]
                      + [f" permit {p} {spec(n, 6)} any reflect TVI-RFLX-V6 timeout 300"
                       for n in n6 for p in ("tcp", "udp", "icmp")]
                      + [" permit icmp any any nd-na", " permit icmp any any nd-ns", " deny ipv6 any any"])
    prep += acl_block("TVI-WAN-IN-V6", 6, [
        f" permit tcp host {isp6} host {wan6} eq bgp", f" permit tcp host {isp6} eq bgp host {wan6}",
        " permit icmp any any nd-na", " permit icmp any any nd-ns", f" permit icmp host {isp6} host {wan6} echo-request",
        f" permit icmp any host {wan6} echo-reply",
        *[f" permit icmp any any {t}" for t in ("unreachable", "packet-too-big", "time-exceeded", "parameter-problem")],
        " evaluate TVI-RFLX-V6", " deny ipv6 any any"])
    vp, dp = "range %d %d" % VOICE_PORTS, "range %d %d" % VIDEO_PORTS
    prep += ["! ---- QoS: danh dau khi vao tu LAN, LLQ trong shaper khi ra WAN ----"]
    for name, a4, a6, ports in (("VOICE", voice4, voice6, vp), ("VIDEO", video4, video6, dp)):
        prep += acl_block(f"TVI-QOS-{name}-V4", 4, [f" permit udp {spec(n, 4)} any {ports}" for n in a4])
        prep += acl_block(f"TVI-QOS-{name}-V6", 6, [f" permit udp {spec(n, 6)} any {ports}" for n in a6])
    prep += acl_block("TVI-QOS-GUEST-V4", 4, [f" permit ip {spec(n, 4)} any" for n in d.nets(GUEST, 4, own)])
    prep += acl_block("TVI-QOS-GUEST-V6", 6, [f" permit ipv6 {spec(n, 6)} any" for n in d.nets(GUEST, 6, own)])
    for name in ("VOICE", "VIDEO", "GUEST"):
        prep += [f"class-map match-any TVI-{name}-IN", f" match access-group name TVI-QOS-{name}-V4",
                 f" match access-group name TVI-QOS-{name}-V6", "!"]
    prep += ["policy-map TVI-LAN-MARK", " class TVI-VOICE-IN", "  set dscp ef", " class TVI-VIDEO-IN",
             "  set dscp af31", " class TVI-GUEST-IN", "  set dscp cs1", " class class-default",
             "  set dscp default", "!"]
    for name, dscp in (("VOICE", "ef"), ("VIDEO", "af31"), ("CONTROL", "cs6")):
        prep += [f"class-map match-all TVI-WAN-{name}", f" match dscp {dscp}", "!"]
    prep += ["policy-map TVI-WAN-LLQ", " class TVI-WAN-VOICE", f"  priority percent {VOICE_PCT} {VOICE_BURST_BYTES}",
             " class TVI-WAN-VIDEO", f"  bandwidth percent {VIDEO_PCT}",
             " class TVI-WAN-CONTROL", f"  bandwidth percent {CONTROL_PCT}",
             " class class-default", "  fair-queue", "!",
             "policy-map TVI-WAN-SHAPE", " class class-default", f"  shape average {SHAPE_BPS}",
             "  service-policy TVI-WAN-LLQ", "!",
             "! Chi dung cho luot do TRUOC cua T10: cung shaper, khong uu tien",
             "policy-map TVI-WAN-SHAPE-FIFO", " class class-default", f"  shape average {SHAPE_BPS}", "!"]

    lan = ("0/1", "0/2", "0/3")
    apply_ = header(host, "BUOC 2: gan NAT, ACL WAN, QoS", "Dan tung khoi; sau moi khoi kiem tra tunnel va BGP.")
    apply_ += ["! --- 2a. NAT", *sum(([f"interface GigabitEthernet{i}", " ip nat inside"] for i in lan), []),
               "interface GigabitEthernet0/0", " ip nat outside",
               "ip nat inside source list TVI-NAT-INSIDE interface GigabitEthernet0/0 overload", "!",
               "! --- 2b. ACL WAN", "interface GigabitEthernet0/0", " ip access-group TVI-WAN-OUT-V4 out",
               " ip access-group TVI-WAN-IN-V4 in", " ipv6 traffic-filter TVI-WAN-OUT-V6 out",
               " ipv6 traffic-filter TVI-WAN-IN-V6 in", "!",
               "! --- 2c. QoS", *sum(([f"interface GigabitEthernet{i}", " service-policy input TVI-LAN-MARK"]
                                     for i in lan[:2]), []),
               "interface GigabitEthernet0/0", " service-policy output TVI-WAN-SHAPE", "!", "! --- 2d. VTY"] + VTY_APPLY
    back = header(host, "ROLLBACK")
    back += ["interface GigabitEthernet0/0", " no service-policy output TVI-WAN-SHAPE",
             " no ip access-group TVI-WAN-OUT-V4 out", " no ip access-group TVI-WAN-IN-V4 in",
             " no ipv6 traffic-filter TVI-WAN-OUT-V6 out", " no ipv6 traffic-filter TVI-WAN-IN-V6 in", "exit",
             "do clear ip nat translation *",
             "no ip nat inside source list TVI-NAT-INSIDE interface GigabitEthernet0/0 overload",
             "interface GigabitEthernet0/0", " no ip nat outside",
             *sum(([f"interface GigabitEthernet{i}", " no ip nat inside"]
                   + ([" no service-policy input TVI-LAN-MARK"] if i != "0/3" else []) for i in lan), []), "!"]
    back += VTY_REMOVE
    return host, prep + vty(d), apply_, back


# ---------------------------------------------------------------- SRV01/SRV02
def kea(d, index):
    me = SERVERS[index].lower()
    subnets = []
    for (site, v), r in sorted(d.vlan.items(), key=lambda x: (SITES[x[0][0]][1], x[0][1])):
        if not r["dhcp_start"]:
            continue
        opts = [{"name": "routers", "data": r["gateway_ipv4"]}]
        if v not in GUEST:
            opts.append({"name": "ntp-servers", "data": ", ".join(d.srv4)})
        subnets.append({"id": SITES[site][1] * 1000 + v, "subnet": r["ipv4_subnet"],
                        "user-context": {"site": site, "vlan": v},
                        "pools": [{"pool": f"{ipa.ip_address(r['dhcp_start'])} - {r['dhcp_end']}"}],
                        "option-data": opts})
    hooks = "/usr/lib/x86_64-linux-gnu/kea/hooks/"
    peer = [{"name": s.lower(), "url": f"http://{ip}:8000/", "role": role, "auto-failover": True,
             "basic-auth-user": "tvi-ha", "basic-auth-password-file": "/etc/kea/tvi-ha.pass"}
            for s, ip, role in zip(SERVERS, d.srv4, ("primary", "standby"))]
    return json.dumps({"Dhcp4": {
        # Chỉ nhận gói từ relay/unicast nên dùng socket UDP; nhờ vậy nftables lọc được cổng 67.
        "interfaces-config": {"interfaces": [f"lab0/{d.srv4[index]}"], "dhcp-socket-type": "udp"},
        "lease-database": {"type": "memfile", "persist": True, "name": "/var/lib/kea/kea-leases4.csv"},
        "multi-threading": {"enable-multi-threading": True, "thread-pool-size": 2, "packet-queue-size": 32},
        "valid-lifetime": 3600, "renew-timer": 1800, "rebind-timer": 3150,
        "option-data": [{"name": "domain-name-servers", "data": ", ".join(d.srv4)},
                        {"name": "domain-name", "data": DOMAIN}],
        "hooks-libraries": [
            {"library": hooks + "libdhcp_lease_cmds.so"},
            {"library": hooks + "libdhcp_ha.so", "parameters": {"high-availability": [{
                "this-server-name": me, "mode": "hot-standby",
                "heartbeat-delay": 5000, "max-response-delay": 15000, "max-ack-delay": 5000,
                "max-unacked-clients": 0, "send-lease-updates": True, "sync-leases": True,
                "multi-threading": {"enable-multi-threading": True, "http-dedicated-listener": True},
                "peers": peer}]}}],
        "subnet4": subnets,
        "loggers": [{"name": "kea-dhcp4", "severity": "INFO", "output_options": [{"output": "stdout"}]}],
    }}, indent=2) + "\n"


def server_files(d, index):
    ip4, ip6, name = d.srv4[index], d.srv6[index], SERVERS[index].lower()
    peer4, peer6 = d.srv4[1 - index], d.srv6[1 - index]
    site4 = [f"10.{o}.0.0/16" for _, o in SITES.values()]
    site6 = [f"2001:db8:{o}::/48" for _, o in SITES.values()]
    f = {"etc/kea/kea-dhcp4.conf": kea(d, index)}
    f[f"etc/netplan/90-{name}.yaml"] = f"""network:
  version: 2
  ethernets:
    lab0:
      dhcp4: false
      dhcp6: false
      accept-ra: false
      addresses:
        - {ip4}/25
        - {ip6}/64
      routes:
        - to: 0.0.0.0/0
          via: 10.10.2.1
        - to: ::/0
          via: fe80::1
          on-link: true
"""
    f["etc/bind/named.conf.options"] = f"""options {{
    directory "/var/cache/bind";
    listen-on {{ 127.0.0.1; {ip4}; }};
    listen-on-v6 {{ ::1; {ip6}; }};
    allow-query {{ localhost; {' '.join(x + ';' for x in site4 + site6)} }};
    allow-transfer {{ none; }};
    recursion no;
    dnssec-validation no;
}};
"""
    zones = []
    for zone, file in ((DOMAIN, f"db.{DOMAIN}"), ("2.10.10.in-addr.arpa", "db.10.10.2")):
        if index == 0:
            zones.append(f"""zone "{zone}" {{
    type primary;
    file "/etc/bind/{file}";
    allow-transfer {{ key "tvi-xfer"; }};
    also-notify {{ {peer4} key "tvi-xfer"; }};
    notify explicit;
}};
""")
        else:
            zones.append(f"""zone "{zone}" {{
    type secondary;
    file "/var/cache/bind/{file}";
    masterfile-format text;
    primaries {{ {peer4} key "tvi-xfer"; }};
}};
""")
    f["etc/bind/named.conf.local"] = 'include "/etc/bind/tvi-xfer.key";\n' + "".join(zones)
    if index == 0:
        soa = (f"$TTL 300\n@ IN SOA {SERVERS[0].lower()}.{DOMAIN}. hostmaster.{DOMAIN}. (\n"
               "    2026121901 300 60 86400 300 )\n"
               + "".join(f"@ IN NS {s.lower()}.{DOMAIN}.\n" for s in SERVERS))
        f[f"etc/bind/db.{DOMAIN}"] = soa + "".join(
            f"{s.lower()} IN A {a}\n{s.lower()} IN AAAA {b}\n" for s, a, b in zip(SERVERS, d.srv4, d.srv6))
        f["etc/bind/db.10.10.2"] = soa + "".join(
            f"{a.rsplit('.', 1)[1]} IN PTR {s.lower()}.{DOMAIN}.\n" for s, a in zip(SERVERS, d.srv4))
    ntp = d.mgmt() + d.loopbacks() + d.nets(CORP + IOT + VOICE)
    ntp6 = d.mgmt(6) + d.loopbacks(6) + d.nets(CORP + IOT + VOICE, 6)
    f["etc/chrony/conf.d/chrony-lab.conf"] = (
        "# Lab co lap: dong bo noi bo, khong chung minh gio UTC chinh xac.\n"
        + (f"server {peer4} iburst\n" if index else "") + f"local stratum {10 + index}\n"
        + f"bindaddress {ip4}\nbindaddress {ip6}\nallow {ip4.rsplit('.', 1)[0]}.0/25\n"
        + "".join(f"allow {n}\n" for n in ntp + ntp6))
    f["etc/rsyslog.d/40-tvi-lab.conf"] = f"""module(load="imudp")
ruleset(name="tviCampus") {{
    action(type="omfile" file="/var/log/tvi-campus.log")
}}
input(type="imudp" address="{ip4}" port="514" ruleset="tviCampus")
input(type="imudp" address="{ip6}" port="514" ruleset="tviCampus")
"""
    f["etc/logrotate.d/tvi-campus"] = """/var/log/tvi-campus.log {
    daily
    rotate 7
    missingok
    notifempty
    compress
    postrotate
        /usr/lib/rsyslog/rsyslog-rotate
    endscript
}
"""
    s = lambda items: "{ " + ", ".join(items) + " }"
    # IOS có thể gửi gói relay bằng IP SVI client hoặc IP cổng ra (P2P 10.S.0.0/24, SVI 70), tùy image.
    relays = [f"10.{o}.0.0/24" for _, o in SITES.values()] + [d.ip(f"TVI-HQ-DIST0{n}", "Vlan70") for n in (1, 2)]
    relays += [d.ip(f"TVI-{site}-DIST0{n}", f"Vlan{v}") for (site, v), r in d.vlan.items() if r["dhcp_start"] for n in (1, 2)]
    clients = d.nets(CORP + GUEST + VOICE + IOT)
    f["etc/nftables.conf"] = f"""#!/usr/sbin/nft -f
# Chi quan ly bang tvi_n4; khong flush bang khac tren may.
table inet tvi_n4 {{}}
delete table inet tvi_n4
table inet tvi_n4 {{
    set mgmt4 {{ type ipv4_addr; flags interval; elements = {s(d.mgmt())}; }}
    set mgmt6 {{ type ipv6_addr; flags interval; elements = {s(d.mgmt(6))}; }}
    set devices4 {{ type ipv4_addr; flags interval; elements = {s(d.mgmt() + d.loopbacks())}; }}
    set devices6 {{ type ipv6_addr; flags interval; elements = {s(d.mgmt(6) + d.loopbacks(6))}; }}
    set relays4 {{ type ipv4_addr; flags interval; elements = {s(relays)}; }}
    set clients4 {{ type ipv4_addr; flags interval; elements = {s(clients)}; }}
    set ntp4 {{ type ipv4_addr; flags interval; elements = {s(ntp)}; }}
    set ntp6 {{ type ipv6_addr; flags interval; elements = {s(ntp6)}; }}
    chain input {{
        type filter hook input priority filter; policy drop;
        ct state established,related accept
        ct state invalid drop
        iif lo accept
        meta l4proto {{ icmp, ipv6-icmp }} accept
        ip saddr @mgmt4 tcp dport 22 accept
        ip6 saddr @mgmt6 tcp dport 22 accept
        ip saddr {s(site4)} meta l4proto {{ tcp, udp }} th dport 53 accept
        ip6 saddr {s(site6)} meta l4proto {{ tcp, udp }} th dport 53 accept
        ip saddr @relays4 udp dport 67 accept
        ip saddr @clients4 udp sport 68 udp dport 67 accept
        ip saddr @ntp4 udp dport 123 accept
        ip6 saddr @ntp6 udp dport 123 accept
        ip saddr @devices4 udp dport 514 accept
        ip6 saddr @devices6 udp dport 514 accept
        ip saddr {peer4} udp dport 123 accept
        ip saddr {peer4} tcp dport 8000 accept
        counter drop
    }}
}}
"""
    f["install.sh"] = INSTALL.replace("@HOST@", name).replace("@IP@", ip4)
    return f


INSTALL = r"""#!/usr/bin/env bash
# Cai cau hinh dich vu cho @HOST@. Chay bang root, tu thu muc chua file nay.
#   ./install.sh secrets   (chi SRV01) tao khoa dung chung, roi chep sang SRV02
#   ./install.sh apply     sao luu, kiem tra cu phap, cai va khoi dong lai
set -euo pipefail
S=/root/tvi-n4-secrets
[[ $EUID == 0 && $(hostname -s) == @HOST@ ]] || { echo "Can chay bang root tren @HOST@."; exit 1; }
cd "$(dirname "$(readlink -f "$0")")"
case "${1:-}" in
secrets)
    [[ @HOST@ == tvi-hq-srv01 ]] || { echo "Tao khoa tren SRV01 roi chep sang."; exit 1; }
    [[ ! -e $S/kea-ha.pass ]] || { echo "$S da co khoa; khong ghi de."; exit 1; }
    install -d -m 700 $S
    (umask 077; od -An -N24 -tx1 /dev/urandom | tr -d ' \n' > $S/kea-ha.pass; tsig-keygen tvi-xfer > $S/tvi-xfer.key)
    echo "Da tao $S. Chep ca thu muc sang SRV02 (quyen 700), khong dua vao Git."
    exit ;;
apply) ;;
*) sed -n 2,4p "$0"; exit 1 ;;
esac
[[ -s $S/kea-ha.pass && -s $S/tvi-xfer.key ]] || { echo "Thieu khoa trong $S."; exit 1; }
for c in kea-dhcp4 named chronyd rsyslogd nft; do command -v $c >/dev/null || { echo "Chua cai $c."; exit 1; }; done
ip -4 -o addr show dev lab0 | grep -q ' @IP@/' || echo "Luu y: lab0 chua co @IP@; chay 'netplan apply' sau khi cai."

B=$(mktemp -d /root/tvi-n4-backup.XXXXXX); echo "Sao luu: $B"
mapfile -t F < <(find etc -type f)
PUBLIC=("${F[@]}")
for f in "${F[@]}"; do [[ ! -e /$f ]] || cp -a --parents "/$f" "$B"; done
for f in etc/kea/tvi-ha.pass etc/bind/tvi-xfer.key; do
    F+=("$f")
    [[ ! -e /$f ]] || cp -a --parents "/$f" "$B"
done
restore() {
    echo "LOI - khoi phuc tu $B"
    for f in "${F[@]}"; do if [[ -e $B/$f ]]; then cp -a "$B/$f" "/$f"; else rm -f "/$f"; fi; done
    if [[ -f $B/reset-started ]]; then
        systemctl stop kea-dhcp4-server
        rm -f /var/lib/kea/kea-leases4.csv /var/lib/kea/kea-leases4.csv.* /var/lib/kea/.tvi-n4
        cp -a "$B/leases/." /var/lib/kea/
    fi
    # nft applies its ruleset atomically. Do not remove a previous table on failure.
    systemctl restart kea-dhcp4-server named chrony rsyslog || true
}
trap restore ERR
install -d -m 750 -o _kea -g _kea /var/lib/kea   # chua co neu Kea chua chay lan nao
for f in "${PUBLIC[@]}"; do install -D -m 644 "$f" "/$f"; done
chmod 600 /etc/netplan/90-@HOST@.yaml
install -m 640 -g "$(id -gn _kea)" $S/kea-ha.pass /etc/kea/tvi-ha.pass
install -m 640 -g bind $S/tvi-xfer.key /etc/bind/tvi-xfer.key
kea-dhcp4 -t /etc/kea/kea-dhcp4.conf >/dev/null
named-checkconf -z >/dev/null
rsyslogd -N1 2>/dev/null
nft -c -f /etc/nftables.conf
# Subnet ID doi theo quy uoc <octet><VLAN>; lease cu mang ID cu nen phai lam lai tu dau (ban cu o $B).
# kea-lfc gop cac file kea-leases4.csv.* luc khoi dong nen phai don ca chung.
if [[ ! -e /var/lib/kea/.tvi-n4 ]]; then
    mkdir -m 700 "$B/leases"
    systemctl stop kea-dhcp4-server
    for f in /var/lib/kea/kea-leases4.csv /var/lib/kea/kea-leases4.csv.*; do
        [[ ! -e $f ]] || cp -a "$f" "$B/leases/"
    done
    touch "$B/reset-started"
    rm -f /var/lib/kea/kea-leases4.csv /var/lib/kea/kea-leases4.csv.*
    touch /var/lib/kea/.tvi-n4
fi
systemctl restart named chrony rsyslog kea-dhcp4-server
sleep 3
for svc in named chrony rsyslog kea-dhcp4-server; do systemctl is-active "$svc"; done
nft -f /etc/nftables.conf
systemctl enable nftables named chrony rsyslog kea-dhcp4-server >/dev/null 2>&1 || true
trap - ERR
echo "XONG. Backup: $B. Review files and active leases before manual rollback."
"""


# ---------------------------------------------------------------- output
def build():
    plan, policy = load()
    d, files = Design(plan), {}
    for site, (folder, _) in SITES.items():
        for no in (1, 2):
            for host, *parts in (dist_files(d, policy, site, no), edge_files(d, site, no)):
                for suffix, lines in zip(("1_prepare", "2_apply", "rollback"), parts):
                    files[f"{folder}/{host}_{suffix}.cfg"] = "\n".join(lines + ["end"]) + "\n"
    for i in (0, 1):
        for name, text in server_files(d, i).items():
            files[f"srv0{i + 1}/{name}"] = text
    for name, text in files.items():
        if not text.isascii():
            raise SystemExit(f"{name}: có ký tự ngoài ASCII, dán console sẽ lỗi")
    return files


def bundle(files, which):
    if which == "traffic":
        members = {"tvi_traffic.py": (ROOT / "lab/tools/tvi_traffic.py").read_text(encoding="utf-8")}
    else:
        members = {k.split("/", 1)[1]: v for k, v in files.items() if k.startswith(which + "/")}
    if which == "srv02":
        for script in ("prepare-srv02.sh", "import-srv02.sh"):
            members[script] = (ROOT / "lab/modules/services" / script).read_text()
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w") as tar:
        for name, text in sorted(members.items()):
            info = tarfile.TarInfo(name)
            info.size, info.mode = len(text.encode()), 0o755 if name.endswith((".sh", ".py")) else 0o644
            tar.addfile(info, io.BytesIO(text.encode()))
    data = base64.encodebytes(gzip.compress(raw.getvalue(), 9, mtime=0)).decode()
    return f"mkdir -p ~/tvi-n4/{which} && base64 -d <<'TVI_EOF' | tar xz -C ~/tvi-n4/{which}\n{data}TVI_EOF\nls -R ~/tvi-n4/{which}\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--bundle", choices=("srv01", "srv02", "traffic"))
    a = ap.parse_args()
    files = build()
    if a.bundle:
        sys.stdout.write(bundle(files, a.bundle))
        return 0
    stale = []
    for name, text in files.items():
        path = OUT / name
        if not path.exists() or path.read_bytes() != text.encode():
            stale.append(name)
            if not a.check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(text.encode())
                if name.endswith(".sh"):
                    path.chmod(0o755)
    print(f"{len(files)} file, {len(stale)} {'lệch so với repo' if a.check else 'đã ghi'}")
    return 1 if a.check and stale else 0


if __name__ == "__main__":
    raise SystemExit(main())
