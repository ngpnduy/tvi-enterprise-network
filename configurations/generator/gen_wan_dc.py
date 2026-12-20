#!/usr/bin/env python3
"""Sinh cấu hình dự kiến WAN/ISP/DC (Người 3) TỪ design-v1 của Người 1.

Mọi địa chỉ IP và port đều đọc từ design/ip-plan.csv và design/link-map.csv
(nguồn chuẩn theo D17, sinh bởi design/tools/gen_design.py). File này chỉ thêm
phần thuộc Người 3: ASN, chính sách BGP, IPsec, EVPN/VXLAN. Khi Người 1 đổi
design rồi chạy lại gen_design.py, chỉ cần chạy lại script này.

    python3 configurations/generator/gen_wan_dc.py          # kiểm tra + ghi file
    python3 configurations/generator/gen_wan_dc.py --check  # chỉ kiểm tra

Không chạm vào thiết bị. Cấu hình xuất ra giữ placeholder <<IKEV2_PSK>>;
render_secrets.py tạo bản nạp được (ngoài git).

Nền tảng giả định (docs/wan-dc/N3_image_feasibility.md):
  * EDGE + ISP: Cisco IOSv 15.x      * SPINE/LEAF: Arista vEOS-lab 4.23+
"""
from __future__ import annotations

import argparse
import csv
import ipaddress
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IP_PLAN = ROOT / "design" / "ip-plan.csv"
LINK_MAP = ROOT / "design" / "link-map.csv"
PSK = "<<IKEV2_PSK>>"
GEN_NOTE = "Sinh bởi configurations/generator/gen_wan_dc.py từ design/ip-plan.csv + link-map.csv - không sửa tay"

# --------------------------------------------------------------------------
# 1. Phần thuộc Người 3 (không phải địa chỉ)
# --------------------------------------------------------------------------
SITES = {"HQ": dict(octet=10, asn=65010, folder="hq", name="HCMC HQ"),
         "HN": dict(octet=20, asn=65020, folder="hanoi", name="Hanoi R&D"),
         "DN": dict(octet=30, asn=65030, folder="danang", name="Da Nang Logistics")}
SITE_ORDER = ["HQ", "HN", "DN"]
HUB = "HQ"
ISPS = {"A": dict(host="TVI-ISPA-R01", asn=65100, edge_no=1),
        "B": dict(host="TVI-ISPB-R01", asn=65200, edge_no=2)}
INET_HOST = "TVI-INET-SRV01"

# OSPF process riêng mỗi site (D13: "process riêng mỗi site"); số process chỉ có nghĩa cục bộ.
OSPF_PID = {"HQ": 10, "HN": 20, "DN": 30}
DC_UNDERLAY_PID = 200      # OSPF fabric DC, tách khỏi campus
DC_BORDER_PID = 210        # OSPF trong VRF tenant tới DIST (area 1 NSSA, xem N3_handoff.md)
DC_BORDER_AREA = "0.0.0.1"

LOCAL_PREF = {1: 200, 2: 150}         # tunnel A (EDGE01/ISP-A) chính, B dự phòng
OSPF_METRIC = {1: 10, 2: 20}          # default + aggregate site khác đưa vào OSPF
BGP_TUNNEL_TIMERS = (5, 15)
TUNNEL_MTU4, TUNNEL_MSS4, TUNNEL_MTU6, TUNNEL_MSS6 = 1400, 1360, 1380, 1340
TUNNEL_BW_KBPS = 10000

DC = dict(asn=65040, vrf="TENANT1", l3vni=50001, vmac="00:1c:73:00:dc:01", mgmt_vrf="MGMT",
          vlans={110: dict(name="DC_APP", vni=10110), 120: dict(name="DC_DB", vni=10120)},
          tenant_agg="10.10.204.0/22")
SPINES = ["TVI-HQ-SPINE01", "TVI-HQ-SPINE02"]
LEAVES = ["TVI-HQ-LEAF01", "TVI-HQ-LEAF02"]



# --------------------------------------------------------------------------
# 2. Đọc design-v1
# --------------------------------------------------------------------------
def load_design():
    plan, links = {}, []
    with IP_PLAN.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["device"] and r["interface"]:
                plan[(r["device"], r["interface"])] = r
    with LINK_MAP.open(encoding="utf-8") as f:
        links = list(csv.DictReader(f))
    return plan, links


PLAN, LINKS = load_design()
WARNINGS: list[str] = []


def addr(dev: str, ifc: str, fam: int = 4, with_len: bool = True) -> str:
    """Địa chỉ của (thiết bị, cổng) theo ip-plan; lỗi nếu design chưa có."""
    r = PLAN.get((dev, ifc))
    if not r:
        raise SystemExit(f"ip-plan.csv thiếu dòng cho {dev} {ifc} - báo Người 1")
    raw = r["device_ipv4" if fam == 4 else "device_ipv6"].split(" ")[0]
    if not raw:
        return ""
    return raw if with_len else raw.split("/")[0]


def link_of(dev: str, port: str) -> dict:
    for lk in LINKS:
        if (lk["device_a"], lk["port_a"]) == (dev, port) or (lk["device_b"], lk["port_b"]) == (dev, port):
            return lk
    raise SystemExit(f"link-map.csv không có link ở {dev} {port}")


def peer_of(dev: str, port: str) -> tuple[str, str]:
    lk = link_of(dev, port)
    if (lk["device_a"], lk["port_a"]) == (dev, port):
        return lk["device_b"], lk["port_b"]
    return lk["device_a"], lk["port_a"]


def ios_name(dev: str, short: str) -> str:
    if dev == "TVI-ISPA-R01" and short == "Gi1/0":
        raise ValueError("ISP-02 requires IOSv Gi0/4 in the design source")
    return short.replace("Gi", "GigabitEthernet") if short.startswith("Gi") else short


def mask_of(cidr: str) -> str:
    return str(ipaddress.ip_interface(cidr).netmask)


def ip_only(cidr: str) -> str:
    return cidr.split("/")[0]


def up6(s: str) -> str:
    return s.upper()


def site_v4(s: str) -> ipaddress.IPv4Network:
    return ipaddress.ip_network(f"10.{SITES[s]['octet']}.0.0/16")


def site_v6(s: str) -> str:
    return up6(f"2001:db8:{SITES[s]['octet']}::/48")


def edge(site: str, n: int) -> str:
    return f"TVI-{site}-EDGE0{n}"


def tunnels_of(dev: str):
    """[(tunnel_if, remote_edge, remote_site, link_id)] từ link-map TUN-*."""
    out = []
    for lk in LINKS:
        if not lk["link_id"].startswith("TUN-"):
            continue
        if lk["device_a"] == dev:
            out.append((lk["port_a"], lk["device_b"], lk["device_b"].split("-")[1], lk["link_id"]))
        elif lk["device_b"] == dev:
            out.append((lk["port_b"], lk["device_a"], lk["device_a"].split("-")[1], lk["link_id"]))
    return sorted(out)


# --------------------------------------------------------------------------
# 3. WAN edge (IOSv)
# --------------------------------------------------------------------------
def prefix_lists(site: str) -> list[str]:
    o = SITES[site]["octet"]
    L = ["! ---- Prefix list (tên theo design-v1 §4) ----",
         "ip prefix-list PL-DEFAULT-V4 seq 5 permit 0.0.0.0/0",
         "ip prefix-list PL-NONE-V4 seq 5 deny 0.0.0.0/0 le 32",
         "ip prefix-list PL-NO-DEFAULT-V4 seq 5 deny 0.0.0.0/0",
         "ip prefix-list PL-NO-DEFAULT-V4 seq 10 permit 0.0.0.0/0 le 32"]
    for i, s in enumerate(SITE_ORDER):
        L.append(f"ip prefix-list PL-TVI-ALL-V4 seq {5 * (i + 1)} permit {site_v4(s)}")
    L.append(f"ip prefix-list PL-SITE-OWN-V4 seq 5 permit {site_v4(site)}")
    L += [f"ip prefix-list PL-AGG-TRIGGER-V4 seq 5 permit 10.{o}.0.1/32",
          f"ip prefix-list PL-AGG-TRIGGER-V4 seq 10 permit 10.{o}.0.2/32"]
    seq = 5
    for s in SITE_ORDER:
        if s != site:
            L.append(f"ip prefix-list PL-TVI-REMOTE-V4 seq {seq} permit {site_v4(s)}")
            seq += 5
    if site == HUB:
        for s in SITE_ORDER:
            if s == HUB:
                continue
            L.append(f"ip prefix-list PL-SITE-{s}-V4 seq 5 permit {site_v4(s)}")
            seq = 5
            for t in SITE_ORDER:
                if t != s:
                    L.append(f"ip prefix-list PL-TVI-EXCEPT-{s}-V4 seq {seq} permit {site_v4(t)}")
                    seq += 5
    L += ["!", "ipv6 prefix-list PL-DEFAULT-V6 seq 5 permit ::/0",
          "ipv6 prefix-list PL-NO-DEFAULT-V6 seq 5 deny ::/0",
          "ipv6 prefix-list PL-NO-DEFAULT-V6 seq 10 permit ::/0 le 128"]
    for i, s in enumerate(SITE_ORDER):
        L.append(f"ipv6 prefix-list PL-TVI-ALL-V6 seq {5 * (i + 1)} permit {site_v6(s)}")
    L.append(f"ipv6 prefix-list PL-SITE-OWN-V6 seq 5 permit {site_v6(site)}")
    L += [f"ipv6 prefix-list PL-AGG-TRIGGER-V6 seq 5 permit 2001:DB8:{o}:FFFF::1/128",
          f"ipv6 prefix-list PL-AGG-TRIGGER-V6 seq 10 permit 2001:DB8:{o}:FFFF::2/128"]
    seq = 5
    for s in SITE_ORDER:
        if s != site:
            L.append(f"ipv6 prefix-list PL-TVI-REMOTE-V6 seq {seq} permit {site_v6(s)}")
            seq += 5
    if site == HUB:
        for s in SITE_ORDER:
            if s == HUB:
                continue
            L.append(f"ipv6 prefix-list PL-SITE-{s}-V6 seq 5 permit {site_v6(s)}")
            seq = 5
            for t in SITE_ORDER:
                if t != s:
                    L.append(f"ipv6 prefix-list PL-TVI-EXCEPT-{s}-V6 seq {seq} permit {site_v6(t)}")
                    seq += 5
    return L


def build_edge(site: str, n: int) -> dict:
    s = SITES[site]
    isp_key = "A" if n == 1 else "B"
    isp = ISPS[isp_key]
    name = edge(site, n)
    peer = edge(site, 2 if n == 1 else 1)
    pid = OSPF_PID[site]
    lo4, lo6 = addr(name, "Loopback0"), addr(name, "Loopback0", 6)
    plo4, plo6 = addr(peer, "Loopback0", 4, False), up6(addr(peer, "Loopback0", 6, False))
    wan4, wan6 = addr(name, "Gi0/0"), addr(name, "Gi0/0", 6)
    isp_dev, isp_port = peer_of(name, "Gi0/0")
    assert isp_dev == isp["host"], f"{name} Gi0/0 nối {isp_dev}, mong đợi {isp['host']}"
    isp4, isp6 = addr(isp_dev, isp_port, 4, False), up6(addr(isp_dev, isp_port, 6, False))
    tuns = []
    for tif, rdev, rsite, lid in tunnels_of(name):
        tuns.append(dict(ifc=tif, rdev=rdev, rsite=rsite, lid=lid,
                         my4=addr(name, tif), my6=addr(name, tif, 6),
                         p4=addr(rdev, tif_of(rdev, name), 4, False),
                         p6=up6(addr(rdev, tif_of(rdev, name), 6, False)),
                         rwan=addr(rdev, "Gi0/0", 4, False)))
    lp = LOCAL_PREF[n]
    L = [f"! {'=' * 72}",
         f"! {name} - CẤU HÌNH DỰ KIẾN (Người 3, WAN edge {s['name']}, ISP-{isp_key})",
         f"! {GEN_NOTE}",
         "! Trạng thái: DRAFT, chưa nạp/kiểm thử trên IOSv; không phải startup-config export.",
         f"! Secret {PSK}: điền bằng configurations/generator/render_secrets.py",
         "! Khối OSPF trên edge thuộc Người 1 (D13) - để sẵn theo design-v1 để module WAN chạy được.",
         "! NAT/ACL/QoS/AAA: Người 4/Người 5 - không có trong file này.",
         f"! {'=' * 72}",
         f"hostname {name}", "!",
         "no ip domain lookup", "ip domain name tvi.lab", "ip cef", "ipv6 unicast-routing", "ipv6 cef", "!",
         "! ---- IKEv2 / IPsec bảo vệ GRE (GRE mang cả IPv4 và IPv6) ----",
         "crypto ikev2 proposal TVI-IKEV2-PROP", " encryption aes-cbc-256", " integrity sha256", " group 14", "!",
         "crypto ikev2 policy TVI-IKEV2-POL", " proposal TVI-IKEV2-PROP", "!",
         "crypto ikev2 keyring TVI-IKEV2-KR"]
    for t in tuns:
        L += [f" peer {t['rdev']}", f"  address {t['rwan']}", f"  pre-shared-key {PSK}", " !"]
    L += ["!", "crypto ikev2 profile TVI-IKEV2-PROF"]
    L += [f" match identity remote address {t['rwan']} 255.255.255.255" for t in tuns]
    L += [f" identity local address {ip_only(wan4)}", " authentication remote pre-share",
          " authentication local pre-share", " keyring local TVI-IKEV2-KR", " dpd 10 3 periodic", "!",
          "crypto ipsec transform-set TVI-TS esp-aes 256 esp-sha256-hmac", " mode transport", "!",
          "crypto ipsec profile TVI-IPSEC-PROF", " set transform-set TVI-TS", " set ikev2-profile TVI-IKEV2-PROF", "!",
          "interface Loopback0", " description ROUTER-ID / iBGP / management (design-v1 §3)",
          f" ip address {ip_only(lo4)} {mask_of(lo4)}", f" ip ospf {pid} area 0",
          f" ipv6 address {up6(lo6)}", f" ipv6 ospf {pid} area 0", "!",
          "interface GigabitEthernet0/0", f" description WAN {link_of(name, 'Gi0/0')['link_id']} to {isp_dev} {isp_port} (AS{isp['asn']})",
          f" ip address {ip_only(wan4)} {mask_of(wan4)}", " no ip redirects", " no ip unreachables", " no ip proxy-arp",
          f" ipv6 address {up6(wan6)}", " ipv6 nd ra suppress all", " no cdp enable", " no shutdown", "!"]
    ospf_ifs = []
    for port in ("Gi0/1", "Gi0/2", "Gi0/3"):
        pdev, pport = peer_of(name, port)
        lid = link_of(name, port)["link_id"]
        a4, a6 = addr(name, port), addr(name, port, 6)
        ifn = ios_name(name, port)
        ospf_ifs.append(ifn)
        L += [f"interface {ifn}", f" description {lid} to {pdev} {pport} [OSPF area 0]",
              f" ip address {ip_only(a4)} {mask_of(a4)}", " no ip redirects", " no ip proxy-arp",
              " ip ospf network point-to-point", f" ip ospf {pid} area 0",
              f" ipv6 address {up6(a6)}", " ipv6 ospf network point-to-point", f" ipv6 ospf {pid} area 0",
              " no shutdown", "!"]
    for t in tuns:
        L += [f"interface {t['ifc']}", f" description {t['lid']} GRE/IPsec to {t['rdev']} via ISP-{isp_key}",
              f" bandwidth {TUNNEL_BW_KBPS}",
              f" ip address {ip_only(t['my4'])} {mask_of(t['my4'])}",
              f" ip mtu {TUNNEL_MTU4}", f" ip tcp adjust-mss {TUNNEL_MSS4}",
              f" ipv6 address {up6(t['my6'])}", f" ipv6 mtu {TUNNEL_MTU6}", f" ipv6 tcp adjust-mss {TUNNEL_MSS6}",
              " tunnel source GigabitEthernet0/0", f" tunnel destination {t['rwan']}",
              " tunnel protection ipsec profile TVI-IPSEC-PROF", " no shutdown", "!"]
    m = OSPF_METRIC[n]
    L += ["! ---- OSPF (Người 1, D13). Không OSPF qua tunnel/ISP. ----",
          "! default-information originate KHÔNG có 'always': iBGP không mang default, nên default chỉ tồn tại",
          "! khi ISP của chính edge còn sống -> mất ISP thì edge tự rút khỏi vai trò cổng Internet.",
          "! redistribute bgp: chỉ aggregate site khác (PL-TVI-REMOTE), một chiều; IOS mặc định không",
          "! redistribute route iBGP, nên chỉ edge đang có đường eBGP tốt nhất mới quảng bá vào OSPF.",
          f"router ospf {pid}", f" router-id {ip_only(lo4)}", " passive-interface default"]
    L += [f" no passive-interface {x}" for x in ospf_ifs]
    L += [f" redistribute bgp {s['asn']} subnets metric {m} metric-type 2 route-map RM-BGP-TO-OSPF-V4",
          f" default-information originate metric {m} metric-type 2", "!",
          f"ipv6 router ospf {pid}", f" router-id {ip_only(lo4)}", " passive-interface default"]
    L += [f" no passive-interface {x}" for x in ospf_ifs]
    L += [f" redistribute bgp {s['asn']} metric {m} metric-type 2 route-map RM-BGP-TO-OSPF-V6",
          f" default-information originate metric {m} metric-type 2", "!"]
    L += prefix_lists(site)
    L += ["!",
          "route-map RM-OSPF-TO-BGP-V4 permit 10",
          " description chỉ Loopback0 của DIST01/02: aggregate /16 chỉ tồn tại khi còn đường tới DIST",
          " match ip address prefix-list PL-AGG-TRIGGER-V4", "!",
          "route-map RM-OSPF-TO-BGP-V6 permit 10",
          " match ipv6 address prefix-list PL-AGG-TRIGGER-V6", "!",
          "route-map RM-BGP-TO-OSPF-V4 permit 10", " description chỉ aggregate site khác",
          " match ip address prefix-list PL-TVI-REMOTE-V4", "!",
          "route-map RM-BGP-TO-OSPF-V6 permit 10", " match ipv6 address prefix-list PL-TVI-REMOTE-V6", "!"]
    for t in tuns:
        acc4 = f"PL-SITE-{t['rsite']}-V4" if site == HUB else "PL-TVI-REMOTE-V4"
        acc6 = f"PL-SITE-{t['rsite']}-V6" if site == HUB else "PL-TVI-REMOTE-V6"
        tag = t["ifc"].upper()
        L += [f"route-map RM-{tag}-IN-V4 permit 10", f" description {t['lid']}: nhận aggregate, LP {lp}",
              f" match ip address prefix-list {acc4}", f" set local-preference {lp}", "!",
              f"route-map RM-{tag}-IN-V6 permit 10", f" match ipv6 address prefix-list {acc6}",
              f" set local-preference {lp}", "!"]
    ka, hold = BGP_TUNNEL_TIMERS
    L += ["! ---- BGP: eBGP ISP, eBGP qua tunnel, iBGP EDGE01-EDGE02 qua Loopback0 (D14) ----",
          f"router bgp {s['asn']}", f" bgp router-id {ip_only(lo4)}", " bgp log-neighbor-changes",
          " no bgp default ipv4-unicast"]
    for p, fam in ((isp4, "IPv4"), (isp6, "IPv6")):
        L += [f" neighbor {p} remote-as {isp['asn']}", f" neighbor {p} description eBGP {isp_dev} {fam}",
              f" neighbor {p} ttl-security hops 1"]
    for t in tuns:
        for p in (t["p4"], t["p6"]):
            L += [f" neighbor {p} remote-as {SITES[t['rsite']]['asn']}",
                  f" neighbor {p} description eBGP {t['lid']} {t['ifc']} {t['rdev']}",
                  f" neighbor {p} ttl-security hops 1", f" neighbor {p} timers {ka} {hold}"]
    for p in (plo4, plo6):
        L += [f" neighbor {p} remote-as {s['asn']}", f" neighbor {p} description iBGP {peer}",
              f" neighbor {p} update-source Loopback0"]
    L += [" !", " address-family ipv4",
          f"  aggregate-address {site_v4(site).network_address} {site_v4(site).netmask} summary-only",
          f"  redistribute ospf {pid} match internal route-map RM-OSPF-TO-BGP-V4",
          f"  neighbor {isp4} activate", f"  neighbor {isp4} prefix-list PL-DEFAULT-V4 in",
          f"  neighbor {isp4} prefix-list PL-NONE-V4 out", f"  neighbor {isp4} maximum-prefix 10"]
    for t in tuns:
        out4 = f"PL-TVI-EXCEPT-{t['rsite']}-V4" if site == HUB else "PL-SITE-OWN-V4"
        L += [f"  neighbor {t['p4']} activate", f"  neighbor {t['p4']} route-map RM-{t['ifc'].upper()}-IN-V4 in",
              f"  neighbor {t['p4']} prefix-list {out4} out", f"  neighbor {t['p4']} maximum-prefix 20"]
    L += [f"  neighbor {plo4} activate", f"  neighbor {plo4} next-hop-self",
          f"  neighbor {plo4} prefix-list PL-NO-DEFAULT-V4 out", " exit-address-family", " !",
          " address-family ipv6", f"  aggregate-address {site_v6(site)} summary-only",
          f"  redistribute ospf {pid} match internal route-map RM-OSPF-TO-BGP-V6",
          f"  neighbor {isp6} activate", f"  neighbor {isp6} prefix-list PL-DEFAULT-V6 in",
          f"  neighbor {isp6} prefix-list PL-SITE-OWN-V6 out", f"  neighbor {isp6} maximum-prefix 10"]
    for t in tuns:
        out6 = f"PL-TVI-EXCEPT-{t['rsite']}-V6" if site == HUB else "PL-SITE-OWN-V6"
        L += [f"  neighbor {t['p6']} activate", f"  neighbor {t['p6']} route-map RM-{t['ifc'].upper()}-IN-V6 in",
              f"  neighbor {t['p6']} prefix-list {out6} out", f"  neighbor {t['p6']} maximum-prefix 20"]
    L += [f"  neighbor {plo6} activate", f"  neighbor {plo6} next-hop-self",
          f"  neighbor {plo6} prefix-list PL-NO-DEFAULT-V6 out", " exit-address-family", "!",
          "! ---- Static: ghim tunnel vào đúng ISP; fail-closed cho lưu lượng nội bộ ----"]
    L += [f"ip route {t['rwan']} 255.255.255.255 {isp4} name UNDERLAY-{t['lid']}" for t in tuns]
    L.append("ip route 10.0.0.0 255.0.0.0 Null0 254 name FAIL-CLOSED-ENTERPRISE-V4")
    L += [f"ipv6 route {site_v6(r)} Null0 254" for r in SITE_ORDER if r != site]
    L += ["!", "ip ssh version 2",
          "! username/AAA lấy từ baseline của Người 4/Người 5 - không lưu ở đây",
          "line con 0", " logging synchronous", "line vty 0 4", " transport input ssh", " login local", "!", "end", ""]
    return dict(hostname=name, platform="ios", folder=s["folder"], asn=s["asn"], text="\n".join(L))


def tif_of(rdev: str, me: str) -> str:
    for tif, other, _s, _l in tunnels_of(rdev):
        if other == me:
            return tif
    raise SystemExit(f"Không thấy tunnel từ {rdev} về {me} trong link-map")


# --------------------------------------------------------------------------
# 4. ISP (IOSv)
# --------------------------------------------------------------------------
def build_isp(key: str) -> dict:
    isp = ISPS[key]
    name = isp["host"]
    other = ISPS["B" if key == "A" else "A"]
    rid = addr(name, "Gi0/3", 4, False)
    L = [f"! {'=' * 72}", f"! {name} - CẤU HÌNH DỰ KIẾN (Người 3, ISP-{key} mô phỏng AS{isp['asn']})",
         f"! {GEN_NOTE}", "! Địa chỉ documentation RFC 5737/3849, chỉ dùng trong lab. DRAFT, chưa kiểm thử.",
         f"! {'=' * 72}", f"hostname {name}", "!", "no ip domain lookup", "ip cef", "ipv6 unicast-routing",
         "ipv6 cef", "!"]
    customers, adv4, cust6 = [], [], {}
    ports = sorted({(lk["port_a"] if lk["device_a"] == name else lk["port_b"]) for lk in LINKS
                    if name in (lk["device_a"], lk["device_b"])})
    for port in ports:
        pdev, pport = peer_of(name, port)
        lk = link_of(name, port)
        a4, a6 = addr(name, port), addr(name, port, 6)
        ifn = ios_name(name, port)
        L += [f"interface {ifn}", f" description {lk['link_id']} to {pdev} {pport}",
              f" ip address {ip_only(a4)} {mask_of(a4)}", " no ip redirects", " no ip proxy-arp",
              f" ipv6 address {up6(a6)}", " no shutdown", "!"]
        if "EDGE" in pdev:
            site = pdev.split("-")[1]
            customers.append((pdev, site, addr(pdev, pport, 4, False), up6(addr(pdev, pport, 6, False))))
        if pdev == INET_HOST:
            adv4.append(lk["ipv4_subnet"])
    blk4 = ipaddress.ip_network(lk_supernet(name), strict=False)
    L += ["ip prefix-list PL-DEFAULT-V4 seq 5 permit 0.0.0.0/0", "ip prefix-list PL-NONE-V4 seq 5 deny 0.0.0.0/0 le 32",
          "ip prefix-list PL-NO-BOGONS-V4 seq 5 deny 10.0.0.0/8 le 32",
          "ip prefix-list PL-NO-BOGONS-V4 seq 10 deny 172.16.0.0/12 le 32",
          "ip prefix-list PL-NO-BOGONS-V4 seq 15 deny 192.168.0.0/16 le 32",
          "ip prefix-list PL-NO-BOGONS-V4 seq 20 deny 0.0.0.0/0",
          "ip prefix-list PL-NO-BOGONS-V4 seq 25 permit 0.0.0.0/0 le 32",
          "ipv6 prefix-list PL-DEFAULT-V6 seq 5 permit ::/0"]
    L += [f"ipv6 prefix-list PL-CUST-{site}-V6 seq 5 permit {site_v6(site)}" for _d, site, _a, _b in customers]
    v6blk = up6(f"2001:db8:{key.lower()}::/48")
    L += ["!", f"ip route {blk4.network_address} {blk4.netmask} Null0 name AGG-ISP-{key}",
          f"ipv6 route {v6blk} Null0", "!",
          f"router bgp {isp['asn']}", f" bgp router-id {rid}", " bgp log-neighbor-changes",
          " no bgp default ipv4-unicast"]
    for dev, site, c4, c6 in customers:
        for p, fam in ((c4, "IPv4"), (c6, "IPv6")):
            L += [f" neighbor {p} remote-as {SITES[site]['asn']}", f" neighbor {p} description CUSTOMER {dev} {fam}",
                  f" neighbor {p} ttl-security hops 1"]
    pport = [p for p in ports if peer_of(name, p)[0] == other["host"]][0]
    odev, oport = peer_of(name, pport)
    o4, o6 = addr(odev, oport, 4, False), up6(addr(odev, oport, 6, False))
    for p in (o4, o6):
        L += [f" neighbor {p} remote-as {other['asn']}", f" neighbor {p} description PEER {odev}"]
    L += [" !", " address-family ipv4", f"  network {blk4.network_address} mask {blk4.netmask}"]
    for n4 in adv4:
        nn = ipaddress.ip_network(n4)
        L.append(f"  network {nn.network_address} mask {nn.netmask}")
    for dev, site, c4, _c6 in customers:
        L += [f"  neighbor {c4} activate", f"  neighbor {c4} default-originate",
              f"  neighbor {c4} prefix-list PL-NONE-V4 in", f"  neighbor {c4} prefix-list PL-DEFAULT-V4 out"]
    L += [f"  neighbor {o4} activate", f"  neighbor {o4} prefix-list PL-NO-BOGONS-V4 in",
          f"  neighbor {o4} prefix-list PL-NO-BOGONS-V4 out", f"  neighbor {o4} maximum-prefix 100",
          " exit-address-family", " !", " address-family ipv6", f"  network {v6blk}"]
    for dev, site, _c4, c6 in customers:
        L += [f"  neighbor {c6} activate", f"  neighbor {c6} default-originate",
              f"  neighbor {c6} prefix-list PL-CUST-{site}-V6 in", f"  neighbor {c6} prefix-list PL-DEFAULT-V6 out",
              f"  neighbor {c6} maximum-prefix 10"]
    L += [f"  neighbor {o6} activate", f"  neighbor {o6} maximum-prefix 100", " exit-address-family", "!",
          "! Quản trị: chỉ console; ISP ngoài phạm vi automation (design-v1 §3).",
          "line con 0", " logging synchronous", "!", "end", ""]
    return dict(hostname=name, platform="ios", folder="isp", asn=isp["asn"], text="\n".join(L))


def lk_supernet(isp_host: str) -> str:
    """/24 chứa các link khách hàng của ISP (từ link-map WAN rows)."""
    nets = [ipaddress.ip_network(lk["ipv4_subnet"]) for lk in LINKS
            if isp_host in (lk["device_a"], lk["device_b"]) and "-WAN-" in lk["link_id"]]
    sup = nets[0].supernet(new_prefix=24)
    assert all(n.subnet_of(sup) for n in nets)
    return str(sup)


# --------------------------------------------------------------------------
# 5. DC (vEOS): underlay OSPF riêng, iBGP EVPN spine RR, symmetric IRB
# --------------------------------------------------------------------------
def eos_header(name: str, role: str) -> list[str]:
    mg4, mg6 = addr(name, "Management1"), addr(name, "Management1", 6)
    gw = PLAN[(name, "Management1")]["gateway_ipv4"]
    return [f"! {'=' * 72}",
            f"! {name} - CẤU HÌNH DỰ KIẾN (Người 3 EVPN/VXLAN; khối underlay OSPF thuộc Người 1)",
            f"! {GEN_NOTE}", f"! Vai trò: {role}. vEOS-lab. DRAFT, chưa nạp/kiểm thử.",
            "! username/AAA: baseline Người 4/Người 5 - không lưu ở đây.", f"! {'=' * 72}",
            f"hostname {name}", "!", "service routing protocols model multi-agent", "!",
            f"vrf instance {DC['mgmt_vrf']}", "!",
            "interface Management1", "   description OOB VLAN 99 qua HQ-ACC02 (design-v1 §3)",
            f"   vrf {DC['mgmt_vrf']}", f"   ip address {mg4}", f"   ipv6 address {mg6}", "!",
            f"ip route vrf {DC['mgmt_vrf']} 0.0.0.0/0 {gw}", "!",
            f"management ssh", f"   vrf {DC['mgmt_vrf']}", "      no shutdown", "!"]


def fabric_ports(name: str):
    out = []
    for lk in LINKS:
        if not lk["link_id"].startswith("DC-FAB"):
            continue
        if lk["device_a"] == name:
            out.append((lk["port_a"], lk["device_b"], lk["port_b"], lk["link_id"]))
        elif lk["device_b"] == name:
            out.append((lk["port_b"], lk["device_a"], lk["port_a"], lk["link_id"]))
    return sorted(out)


def underlay_block(name: str, ports, extra_nets) -> list[str]:
    lo0 = addr(name, "Loopback0", 4, False)
    L = ["! ---- Underlay OSPF DC (Người 1): IPv4-only, chỉ trong fabric ----",
         f"router ospf {DC_UNDERLAY_PID}", f"   router-id {lo0}", "   passive-interface default"]
    L += [f"   no passive-interface {p}" for p in ports]
    L += [f"   network {n} area 0.0.0.0" for n in extra_nets] + ["   max-lsa 12000", "!"]
    return L


def build_spine(name: str) -> dict:
    L = eos_header(name, "spine / EVPN route reflector (không phải VTEP)")
    lo0 = addr(name, "Loopback0")
    L += ["interface Loopback0", "   description ROUTER-ID / EVPN", f"   ip address {lo0}", "!"]
    ports, nets = [], [str(ipaddress.ip_interface(lo0).network)]
    for port, pdev, pport, lid in fabric_ports(name):
        a = addr(name, port)
        ports.append(port)
        nets.append(str(ipaddress.ip_interface(a).network))
        L += [f"interface {port}", f"   description {lid} to {pdev} {pport}", "   mtu 9214", "   no switchport",
              f"   ip address {a}", "   ip ospf network point-to-point", "!"]
    L += ["ip routing", "!"] + underlay_block(name, ports, nets)
    L += [f"router bgp {DC['asn']}", f"   router-id {ip_only(lo0)}", "   no bgp default ipv4-unicast",
          "   neighbor LEAF-EVPN peer group", f"   neighbor LEAF-EVPN remote-as {DC['asn']}",
          "   neighbor LEAF-EVPN update-source Loopback0", "   neighbor LEAF-EVPN route-reflector-client",
          "   neighbor LEAF-EVPN send-community extended"]
    L += [f"   neighbor {addr(lf, 'Loopback0', 4, False)} peer group LEAF-EVPN" for lf in LEAVES]
    L += ["   !", "   address-family evpn", "      neighbor LEAF-EVPN activate", "!", "end", ""]
    return dict(hostname=name, platform="eos", folder="dc", asn=DC["asn"], role="spine", text="\n".join(L))


def tenant_vlans():
    out = {}
    for (dev, ifc), r in PLAN.items():
        if dev in LEAVES and ifc.startswith("Vlan"):
            vid = int(ifc[4:])
            out[vid] = dict(v4=r["ipv4_subnet"], v6=r["ipv6_prefix"], gw4=r["gateway_ipv4"], gw6=r["gateway_ipv6"])
    return dict(sorted(out.items()))


def build_leaf(name: str, poc: bool = False) -> dict:
    other = LEAVES[1 - LEAVES.index(name)]
    lo0, lo1 = addr(name, "Loopback0"), addr(name, "Loopback1")
    vlans = tenant_vlans()
    if poc:
        vlans = {110: vlans[110]}
    L = eos_header(name, "leaf / VTEP / anycast gateway / border tới campus" if not poc
                   else "PoC EVPN 2 NODE (không spine, không biên) - chỉ dùng trong lab/modules/dc")
    for vid in vlans:
        L += [f"vlan {vid}", f"   name {DC['vlans'][vid]['name']}", "!"]
    L += [f"vrf instance {DC['vrf']}", "!", f"ip virtual-router mac-address {DC['vmac']}", "!",
          "interface Loopback0", "   description ROUTER-ID / EVPN", f"   ip address {lo0}", "!",
          "interface Loopback1", "   description VTEP SOURCE", f"   ip address {lo1}", "!"]
    nets = [str(ipaddress.ip_interface(lo0).network), str(ipaddress.ip_interface(lo1).network)]
    ports = []
    if poc:
        L += ["interface Ethernet1", f"   description PoC P2P to {other} Ethernet1 (chỉ lab PoC)", "   mtu 9214",
              "   no switchport", f"   ip address 10.10.201.{14 + LEAVES.index(name)}/31",
              "   ip ospf network point-to-point", "!"]
        ports, nets = ["Ethernet1"], nets + ["10.10.201.14/31"]
    else:
        for port, pdev, pport, lid in fabric_ports(name):
            a = addr(name, port)
            ports.append(port)
            nets.append(str(ipaddress.ip_interface(a).network))
            L += [f"interface {port}", f"   description {lid} to {pdev} {pport}", "   mtu 9214",
                  "   no switchport", f"   ip address {a}", "   ip ospf network point-to-point", "!"]
        b4, b6 = addr(name, "Ethernet3"), addr(name, "Ethernet3", 6)
        bdev, bport = peer_of(name, "Ethernet3")
        L += ["interface Ethernet3", f"   description {link_of(name, 'Ethernet3')['link_id']} to {bdev} {bport} (VRF {DC['vrf']})",
              "   no switchport", f"   vrf {DC['vrf']}", f"   ip address {b4}",
              "   ip ospf network point-to-point",
              f"   ! STAGE2 IPv6 (sau khi IPv4 PASS): ipv6 address {b6}", "!"]
    for lk in LINKS:
        if lk["link_id"].startswith("DC-ACC") and lk["device_a"] == name and (not poc or lk["allowed_vlans"] == "110"):
            L += [f"interface {lk['port_a']}", f"   description {lk['link_id']} to {lk['device_b']} (VLAN {lk['allowed_vlans']})",
                  "   switchport mode access", f"   switchport access vlan {lk['allowed_vlans']}",
                  "   spanning-tree portfast", "!"]
    for vid, v in vlans.items():
        plen = ipaddress.ip_network(v["v4"]).prefixlen
        L += [f"interface Vlan{vid}", f"   description ANYCAST GW {DC['vlans'][vid]['name']}", f"   vrf {DC['vrf']}",
              f"   ip address virtual {v['gw4']}/{plen}",
              f"   ! STAGE2 IPv6: ipv6 address virtual {v['gw6']}/64", "!"]
    L += ["interface Vxlan1", "   vxlan source-interface Loopback1", "   vxlan udp-port 4789"]
    L += [f"   vxlan vlan {vid} vni {DC['vlans'][vid]['vni']}" for vid in vlans]
    L += [f"   vxlan vrf {DC['vrf']} vni {DC['l3vni']}", "!", "ip routing", f"ip routing vrf {DC['vrf']}", "!"]
    L += underlay_block(name, ports, nets)
    if not poc:
        bnet = str(ipaddress.ip_interface(addr(name, "Ethernet3")).network)
        L += [f"! ---- Biên VRF {DC['vrf']} <-> campus: OSPF area {DC_BORDER_AREA} NSSA (đề xuất N1.4, xem N3_handoff.md) ----",
              "! Leaf chỉ đưa tenant 10.10.204.0/22 ra campus; DIST (ABR, nssa no-summary) chỉ gửi default vào DC.",
              f"ip prefix-list PL-DC-TENANT seq 5 permit {DC['tenant_agg']} le 24", "!",
              "route-map RM-DC-TENANT-OUT permit 10", "   match ip address prefix-list PL-DC-TENANT", "!",
              f"router ospf {DC_BORDER_PID} vrf {DC['vrf']}", f"   router-id {ip_only(addr(name, 'Ethernet3'))}",
              "   passive-interface default", "   no passive-interface Ethernet3",
              f"   network {bnet} area {DC_BORDER_AREA}", f"   area {DC_BORDER_AREA} nssa",
              "   redistribute connected route-map RM-DC-TENANT-OUT", "   max-lsa 12000", "!"]
    peers = [addr(s, "Loopback0", 4, False) for s in SPINES] if not poc else [addr(other, "Loopback0", 4, False)]
    grp = "SPINE-EVPN" if not poc else "POC-EVPN"
    L += [f"router bgp {DC['asn']}", f"   router-id {ip_only(lo0)}", "   no bgp default ipv4-unicast",
          "   maximum-paths 4 ecmp 4", f"   neighbor {grp} peer group", f"   neighbor {grp} remote-as {DC['asn']}",
          f"   neighbor {grp} update-source Loopback0", f"   neighbor {grp} send-community extended"]
    L += [f"   neighbor {p} peer group {grp}" for p in peers]
    for vid in vlans:
        vni = DC["vlans"][vid]["vni"]
        L += ["   !", f"   vlan {vid}", f"      rd {ip_only(lo0)}:{vni}", f"      route-target both {DC['asn']}:{vni}",
              "      redistribute learned"]
    L += ["   !", "   address-family evpn", f"      neighbor {grp} activate", "   !", f"   vrf {DC['vrf']}",
          f"      rd {ip_only(lo0)}:{DC['l3vni']}", f"      route-target import evpn {DC['asn']}:{DC['l3vni']}",
          f"      route-target export evpn {DC['asn']}:{DC['l3vni']}", "      redistribute connected"]
    if not poc:
        L.append("      redistribute ospf")
    L += ["!", "end", ""]
    return dict(hostname=name, platform="eos", folder="dc", asn=DC["asn"], role="poc" if poc else "leaf", text="\n".join(L))


# --------------------------------------------------------------------------
# 6. File phụ: SIM-LAN cho module WAN, snippet phía DIST, INET-SRV01
# --------------------------------------------------------------------------
def sim_lan_snippet() -> str:
    L = ["! CHỈ DÙNG TRONG lab/modules/wan khi chưa có DIST: tạo prefix LAN giả để aggregate /16, /48 xuất hiện.",
         "! Dùng dải dự trữ 10.S.250.0/24 (thuộc 10.S.128.0/17 dự trữ, D08). KHÔNG đưa vào bản tích hợp.",
         f"! {GEN_NOTE}", ""]
    for site in SITE_ORDER:
        o, asn = SITES[site]["octet"], SITES[site]["asn"]
        for n in (1, 2):
            L += [f"! ---- {edge(site, n)} ----", "interface Loopback250", " description SIM-LAN (chỉ module WAN)",
                  f" ip address 10.{o}.250.{n} 255.255.255.255", f" ipv6 address 2001:DB8:{o}:FA::{n}/128", "!",
                  f"router bgp {asn}", " address-family ipv4", f"  network 10.{o}.250.{n} mask 255.255.255.255",
                  " exit-address-family", " address-family ipv6", f"  network 2001:DB8:{o}:FA::{n}/128",
                  " exit-address-family", "!"]
    L += ["! ---- GỠ trước khi tích hợp (thay ASN/địa chỉ theo từng edge) ----",
          "! router bgp <ASN> / address-family ipv4 / no network 10.S.250.N mask 255.255.255.255",
          "! router bgp <ASN> / address-family ipv6 / no network 2001:DB8:S:FA::N/128",
          "! no interface Loopback250", ""]
    return "\n".join(L)


def dist_snippet() -> str:
    L = [f"! Phía DIST cần khớp với edge/DC của Người 3. Người 1 (OSPF) / Người 2 (cấu hình DIST) nhập.",
         f"! {GEN_NOTE}", ""]
    for site in SITE_ORDER:
        pid = OSPF_PID[site]
        for d in ("DIST01", "DIST02"):
            dev = f"TVI-{site}-{d}"
            L.append(f"! ---- {dev} (OSPF process {pid}, cùng số với edge của site) ----")
            for port in ("Gi1/1", "Gi1/2"):
                a4, a6 = addr(dev, port), addr(dev, port, 6)
                pdev, pport = peer_of(dev, port)
                L += [f"interface {ios_name(dev, port)}", f" description {link_of(dev, port)['link_id']} to {pdev} {pport}",
                      " no switchport", f" ip address {ip_only(a4)} {mask_of(a4)}", " ip ospf network point-to-point",
                      f" ip ospf {pid} area 0", f" ipv6 address {up6(a6)}", " ipv6 ospf network point-to-point",
                      f" ipv6 ospf {pid} area 0", " no shutdown", "!"]
            if site == "HQ":
                a4 = addr(dev, "Gi1/3")
                pdev, pport = peer_of(dev, "Gi1/3")
                L += [f"! Biên DC (đề xuất N1.4): area {DC_BORDER_AREA} NSSA totally-stubby -> leaf chỉ nhận default;",
                      f"! tenant {DC['tenant_agg']} vào campus dưới dạng 1 summary.",
                      "interface GigabitEthernet1/3", f" description {link_of(dev, 'Gi1/3')['link_id']} to {pdev} {pport}",
                      " no switchport", f" ip address {ip_only(a4)} {mask_of(a4)}", " ip ospf network point-to-point",
                      f" ip ospf {pid} area {DC_BORDER_AREA}", " no shutdown", "!",
                      f"router ospf {pid}", f" area {DC_BORDER_AREA} nssa no-summary",
                      f" summary-address {ipaddress.ip_network(DC['tenant_agg']).network_address} "
                      f"{ipaddress.ip_network(DC['tenant_agg']).netmask}", "!"]
        L.append("")
    return "\n".join(L)


def inet_snippet() -> str:
    a4, a6 = addr(INET_HOST, "eth0"), addr(INET_HOST, "eth0", 6)
    r = PLAN[(INET_HOST, "eth0")]
    return "\n".join([f"# {INET_HOST} (Linux/Alpine trong GNS3) - đích ping/traceroute cho T07 local breakout",
                      f"# {GEN_NOTE}",
                      f"ip addr add {a4} dev eth0", f"ip route add default via {r['gateway_ipv4']}",
                      f"ip -6 addr add {a6} dev eth0", f"ip -6 route add default via {r['gateway_ipv6']}",
                      "# Tùy chọn dịch vụ thử: python3 -m http.server 80", ""])


# --------------------------------------------------------------------------
# 7. Kiểm tra nhất quán
# --------------------------------------------------------------------------
def check(devs: list[dict]) -> list[str]:
    errs = []
    owner = {}
    for (dev, ifc), r in PLAN.items():
        for k in ("device_ipv4", "device_ipv6"):
            v = r[k].split(" ")[0]
            if v and v != "-" and "anycast" not in r[k] and "/" in v:
                owner.setdefault(str(ipaddress.ip_interface(v).ip), dev)
    by_host = {d["hostname"]: d for d in devs}
    for d in devs:
        # mọi địa chỉ trên interface phải có trong ip-plan và thuộc đúng thiết bị
        for m in re.finditer(r"^ +ip address (?:virtual )?(\d+\.\d+\.\d+\.\d+)[ /]", d["text"], re.M):
            o = owner.get(m.group(1))
            if "PoC" in d["text"][:600] and m.group(1).startswith("10.10.201.1"):
                continue
            if o is None and "virtual" not in m.group(0):
                errs.append(f"{d['hostname']}: {m.group(1)} không có trong ip-plan.csv")
            elif o and o != d["hostname"]:
                errs.append(f"{d['hostname']}: {m.group(1)} thuộc {o} theo ip-plan")
        if d["platform"] != "ios":
            continue
        mine = {ip for ip, o in owner.items() if o == d["hostname"]}
        for m in re.finditer(r"^ neighbor (\S+) remote-as (\d+)$", d["text"], re.M):
            p = str(ipaddress.ip_address(m.group(1)))
            pd = by_host.get(owner.get(p, ""))
            if not pd:
                errs.append(f"{d['hostname']}: neighbor {p} không thuộc thiết bị nào được sinh")
                continue
            if pd["asn"] != int(m.group(2)):
                errs.append(f"{d['hostname']}: neighbor {p} remote-as {m.group(2)} nhưng {pd['hostname']} là AS{pd['asn']}")
            back = {str(ipaddress.ip_address(x)) for x in
                    re.findall(rf"^ neighbor (\S+) remote-as {d['asn']}$", pd["text"], re.M)}
            if not mine & back:
                errs.append(f"{d['hostname']}->{pd['hostname']}: phía kia không có neighbor ngược lại")
        for m in re.finditer(r"interface (Tunnel\d+)\n(?:.*\n)*? tunnel destination (\S+)", d["text"]):
            far = by_host.get(owner.get(m.group(2), ""))
            if not far or "tunnel destination" not in far["text"]:
                errs.append(f"{d['hostname']} {m.group(1)}: đích {m.group(2)} không phải IP WAN của edge có tunnel")
            if f"ip route {m.group(2)} 255.255.255.255" not in d["text"]:
                errs.append(f"{d['hostname']} {m.group(1)}: thiếu route ghim underlay tới {m.group(2)}")
    leaves = [d for d in devs if d.get("role") == "leaf"]
    if len({frozenset(re.findall(r"vxlan vlan (\d+) vni (\d+)", d["text"])) for d in leaves}) > 1:
        errs.append("bảng VLAN->VNI hai leaf khác nhau")
    for d in devs:
        if re.search(r"pre-shared-key (?!<<IKEV2_PSK>>)", d["text"]):
            errs.append(f"{d['hostname']}: có secret thật trong file")
    return errs


def ascii_fold(text: str) -> str:
    """IOS/EOS console không chịu tốt UTF-8: bỏ dấu tiếng Việt trong file cấu hình (giống config Người 2)."""
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFKD", text)
    out = "".join(c for c in text if not unicodedata.combining(c))
    out = out.replace("\u2192", "->").replace("\u2194", "<->").replace("\u2013", "-").replace("\u2014", "-").replace("\u00a7", "sec.")
    bad = sorted({c for c in out if ord(c) > 127})
    if bad:
        raise SystemExit(f"Ký tự không phải ASCII còn sót: {bad}")
    return out


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(ascii_fold(text), encoding="utf-8", newline="\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="chỉ kiểm tra, không ghi file")
    args = ap.parse_args()
    devs = [build_isp(k) for k in ISPS]
    devs += [build_edge(s, n) for s in SITE_ORDER for n in (1, 2)]
    devs += [build_spine(s) for s in SPINES] + [build_leaf(lf) for lf in LEAVES]
    poc = [build_leaf(lf, poc=True) for lf in LEAVES]
    errs = check(devs + poc)
    for w in sorted(set(WARNINGS)):
        print("CẢNH BÁO:", w)
    if errs:
        print("LỖI NHẤT QUÁN:")
        for e in errs:
            print("  -", e)
        return 1
    print(f"OK: {len(devs)} thiết bị khớp design-v1 (IP theo ip-plan, BGP hai chiều, đích tunnel, VNI)")
    wan = ROOT / "lab/modules/wan"
    outputs = {
        ROOT / "configurations" / d["folder"] / f"{d['hostname']}_intended.cfg": d["text"]
        for d in devs
    }
    for d in poc:
        outputs[ROOT / "lab/modules/dc/poc-2node" / f"{d['hostname']}_poc.cfg"] = d["text"]
    outputs[wan / "sim-lan-loopbacks.cfg"] = sim_lan_snippet()
    outputs[wan / "TVI-INET-SRV01_setup.sh"] = inet_snippet()
    outputs[ROOT / "docs/wan-dc/N3_dist_side_snippets.cfg"] = dist_snippet()
    if args.check:
        stale = [p.relative_to(ROOT) for p, body in outputs.items()
                 if not p.is_file() or p.read_text(encoding="utf-8") != ascii_fold(body)]
        if stale:
            print("Thiếu hoặc khác cấu hình sinh từ thiết kế:", *stale, sep="\n  ")
            return 1
        print(f"OK: {len(outputs)} file WAN/DC và PoC khớp với bộ sinh")
        return 0
    for path, body in outputs.items():
        write(path, body)
    print("Đã ghi: configurations/{isp,hq,hanoi,danang,dc}/*_intended.cfg, lab/modules/{wan,dc}/, "
          "docs/wan-dc/N3_dist_side_snippets.cfg")
    return 0


if __name__ == "__main__":
    sys.exit(main())
