#!/usr/bin/env python3
"""Sinh design/ip-plan.csv và design/link-map.csv từ MỘT nguồn dữ liệu (file này).

Owner: Người 1. Cách dùng (từ thư mục gốc repo):
    python3 design/tools/gen_design.py

Muốn đổi số host/VLAN/link: sửa phần CẤU HÌNH bên dưới rồi chạy lại, KHÔNG sửa tay CSV.
Script tự kiểm tra overlap IPv4/IPv6 và dừng (exit 1) nếu phát hiện lỗi.

QUAN TRỌNG: số host trong SITES là GIẢ ĐỊNH (đề chỉ cho tổng theo site, xem capacity-plan.csv). Các dòng dùng số giả
định có status DRAFT_ASSUMED_HOSTS. Khi có số liệu thật, sửa và đổi HOSTS_VERIFIED = True.
"""
import csv
import ipaddress as ip
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

# ============================ CẤU HÌNH ============================
HOSTS_VERIFIED = False
GROWTH = 0.30            # dự phòng tăng trưởng 30%
INFRA_RESERVED = 20      # 20 usable đầu mỗi subnet: .1 VIP, .2 DIST01, .3 DIST02, .4-.20 static/dự trữ

VLAN_NAMES = {10: "EXEC_FINANCE", 20: "RND_ENGINEERING", 30: "LOGISTICS_OPS", 40: "GUEST",
              50: "IOT", 60: "VOICE", 70: "SERVERS", 99: "MANAGEMENT", 999: "BLACKHOLE"}
NO_DHCP = {70, 99}       # SERVERS, MANAGEMENT: chỉ static
# VLAN ghim cố định (D18): không phụ thuộc số host -> IP server/mgmt ổn định cho ACL, inventory, config.
# Nằm trong khối hạ tầng 10.S.0.0/22; script báo lỗi nếu nhu cầu vượt dung lượng.
PINNED = {70: "10.{o}.2.0/25", 99: "10.{o}.1.0/25"}

# hosts: VLAN -> số endpoint (GIẢ ĐỊNH). iot: VLAN zone -> số thiết bị (tổng 10.000 IoT).
SITES = {
    "HQ": {"octet": 10, "asn": 65010,
           "hosts": {10: 200, 20: 600, 30: 150, 40: 400, 60: 950, 70: 40, 99: 60},
           "iot": {50: 1000, 150: 1000}},
    "HN": {"octet": 20, "asn": 65020,
           "hosts": {10: 80, 20: 300, 30: 300, 40: 250, 60: 680, 99: 40},
           "iot": {50: 1000, 150: 1000, 151: 1000, 152: 1000}},
    "DN": {"octet": 30, "asn": 65030,
           "hosts": {10: 50, 20: 150, 30: 400, 40: 200, 60: 600, 99: 40},
           "iot": {50: 1000, 150: 1000, 151: 1000, 152: 1000}},
}

ISPA, ISPB, INET = "TVI-ISPA-R01", "TVI-ISPB-R01", "TVI-INET-SRV01"
ISP_PORT = {"HQ": "Gi0/0", "HN": "Gi0/1", "DN": "Gi0/2"}
ISP_V4 = {ISPA: "192.0.2.0/24", ISPB: "198.51.100.0/24"}       # RFC 5737 documentation
ISP_V6 = {ISPA: "2001:db8:a", ISPB: "2001:db8:b"}
ISP_IDX = {"HQ": 0, "HN": 1, "DN": 2}

O1, O2, O3, O4, O5 = "Người 1", "Người 2", "Người 3", "Người 4", "Người 5"
# ==================================================================

def h(site, role):
    return f"TVI-{site}-{role}"


def status():
    return "DRAFT" if HOSTS_VERIFIED else "DRAFT_ASSUMED_HOSTS"


def prefix_for(hosts):
    need = math.ceil(hosts * (1 + GROWTH)) + INFRA_RESERVED
    for p in range(30, 7, -1):
        if 2 ** (32 - p) - 2 >= need:
            return p, need
    raise ValueError(hosts)


def allocate(free, plen):
    free.sort(key=lambda n: int(n.network_address))
    for i, blk in enumerate(free):
        if blk.prefixlen <= plen:
            sub = next(blk.subnets(new_prefix=plen))
            free.pop(i)
            free.extend(blk.address_exclude(sub))
            return sub
    raise RuntimeError(f"Hết không gian cho /{plen}")


def off(net, n):
    return str(net.network_address + n)


plan, links = [], []


def prow(site, vlan, purpose, v4, v6, gw4, gw6, dev, intf, a4, a6,
         d1="", d2="", req="", spare="", owner=O1, st=None):
    plan.append(dict(site=site, vlan_id=vlan, purpose=purpose, ipv4_subnet=v4, ipv6_prefix=v6,
                     gateway_ipv4=gw4, gateway_ipv6=gw6, device=dev, interface=intf,
                     device_ipv4=a4, device_ipv6=a6, dhcp_start=d1, dhcp_end=d2,
                     host_requirement=req, growth_reserve=spare, owner=owner,
                     status=st or "DRAFT"))


def link(lid, a, pa, b, pb, ltype, vlans="", v4="", v6="", owner=O1):
    links.append(dict(link_id=lid, device_a=a, port_a=pa, device_b=b, port_b=pb, link_type=ltype,
                      allowed_vlans=vlans, ipv4_subnet=v4, ipv6_prefix=v6, owner=owner,
                      status="DRAFT"))


def p2p(site, lid, a, ia, b, ib, net4, net6, ltype, owner, purpose, vlan="-", slash31=False):
    n4 = ip.ip_network(net4)
    a4, b4 = (off(n4, 0), off(n4, 1)) if slash31 else (off(n4, 1), off(n4, 2))
    pfx = n4.prefixlen
    n6 = ip.ip_network(net6) if net6 else None
    a6 = f"{n6.network_address + 1}/{n6.prefixlen}" if n6 else ""
    b6 = f"{n6.network_address + 2}/{n6.prefixlen}" if n6 else ""
    link(lid, a, ia, b, ib, ltype, "", net4, net6 or "", owner)
    prow(site, vlan, purpose, net4, net6 or "", "", "", a, ia, f"{a4}/{pfx}", a6, owner=owner)
    prow(site, vlan, purpose, net4, net6 or "", "", "", b, ib, f"{b4}/{pfx}", b6, owner=owner)


for site, cfg in SITES.items():
    o = cfg["octet"]
    v6 = f"2001:db8:{o}"
    D1, D2, A1, A2, E1, E2 = (h(site, r) for r in ("DIST01", "DIST02", "ACC01", "ACC02", "EDGE01", "EDGE02"))

    # ---- VLSM cho VLAN người dùng/voice/server/mgmt: pool 10.S.4.0 - 10.S.63.255 ----
    free = [ip.ip_network(f"10.{o}.4.0/22"), ip.ip_network(f"10.{o}.8.0/21"),
            ip.ip_network(f"10.{o}.16.0/20"), ip.ip_network(f"10.{o}.32.0/19")]
    iot_free = [ip.ip_network(f"10.{o}.64.0/18")]   # pool IoT riêng
    reqs = [(v, n, False) for v, n in cfg["hosts"].items()] + [(v, n, True) for v, n in cfg["iot"].items()]
    sized = sorted(((prefix_for(n), v, n, iot) for v, n, iot in reqs), key=lambda x: (x[0][0], x[1]))
    alloc = {}
    for (plen, need), v, n, iot in sized:
        if v in PINNED:
            net = ip.ip_network(PINNED[v].format(o=o))
            if net.num_addresses - 2 < need:
                sys.exit(f"{site} VLAN {v}: cần {need} địa chỉ, khối ghim {net} không đủ")
            alloc[v] = (net, n, need)
            continue
        alloc[v] = (allocate(iot_free if iot else free, plen), n, need)

    all_vlans = sorted(alloc)
    for v in all_vlans:
        net, n, need = alloc[v]
        if v in cfg["iot"]:
            zone = list(cfg["iot"]).index(v) + 1
            name = "IOT" if v == 50 else f"IOT_Z{zone}"
            purpose = f"{name} (IoT zone {zone})"
        else:
            purpose = VLAN_NAMES[v]
        p6 = f"{v6}:{v}::/64"
        gw4, gw6 = off(net, 1), "fe80::1"
        d1, d2 = ("", "") if v in NO_DHCP else (off(net, INFRA_RESERVED + 1), str(net.broadcast_address - 1))
        cap = net.num_addresses - 2
        spare = f"cap {cap}; spare {cap - n - INFRA_RESERVED}"
        st = status()
        for dev, k in ((D1, 2), (D2, 3)):
            prow(site, v, purpose, str(net), p6, gw4, gw6, dev, f"Vlan{v}",
                 f"{off(net, k)}/{net.prefixlen}", f"{v6}:{v}::{k}/64", d1, d2, n, spare,
                 owner=f"{O1} (IP) / {O2} (FHRP)", st=st)
        if v == 99:
            statics = [(A1, "Vlan99", 11), (A2, "Vlan99", 12)]
            if site == "HQ":
                statics += [(h("HQ", r), "Management1", k) for r, k in
                            (("SPINE01", 13), ("SPINE02", 14), ("LEAF01", 15), ("LEAF02", 16))]
                statics += [(h("HQ", "AUTO01"), "eth0", 20)]
            for dev, intf, k in statics:
                prow(site, 99, "MANAGEMENT static", str(net), p6, gw4, gw6, dev, intf,
                     f"{off(net, k)}/{net.prefixlen}", f"{v6}:99::{k}/64", req=n, spare=spare,
                     owner=O5 if "AUTO" in dev else (O3 if "SPINE" in dev or "LEAF" in dev else O2), st=st)
        if v == 70:
            for dev, k in ((h("HQ", "SRV01"), 11), (h("HQ", "SRV02"), 12)):
                prow(site, 70, "SERVERS static (DHCP/DNS/NTP/Syslog)", str(net), p6, gw4, gw6, dev, "eth0",
                     f"{off(net, k)}/{net.prefixlen}", f"{v6}:70::{k}/64", req=n, spare=spare, owner=O4, st=st)
    prow(site, 999, "BLACKHOLE (cổng không dùng, shutdown)", "-", "-", "-", "-", "all access/dist",
         "unused ports", "-", "-", owner=O2)

    # ---- Loopback0: router-id + management cho router ----
    for k, dev in enumerate((D1, D2, E1, E2), start=1):
        prow(site, "-", "Loopback0 (router-id; mgmt cho EDGE)", f"10.{o}.0.0/27", f"{v6}:ffff::/64",
             "", "", dev, "Loopback0", f"10.{o}.0.{k}/32", f"{v6}:ffff::{k}/128")

    # ---- Link L2 ----
    vl = ",".join(str(v) for v in all_vlans)
    link(f"{site}-L2-01", D1, "Gi0/0", D2, "Gi0/0", "L2 trunk, LACP Po1 member", vl, owner=O2)
    link(f"{site}-L2-02", D1, "Gi0/1", D2, "Gi0/1", "L2 trunk, LACP Po1 member", vl, owner=O2)
    link(f"{site}-L2-03", D1, "Gi0/3", A1, "Gi0/0", "L2 trunk uplink", vl, owner=O2)
    link(f"{site}-L2-04", D2, "Gi0/3", A1, "Gi0/1", "L2 trunk uplink", vl, owner=O2)
    link(f"{site}-L2-05", D1, "Gi1/0", A2, "Gi0/0", "L2 trunk uplink", vl, owner=O2)
    link(f"{site}-L2-06", D2, "Gi1/0", A2, "Gi0/1", "L2 trunk uplink", vl, owner=O2)

    # ---- Link L3 nội bộ: 10.S.0.32/27 chia /30 ----
    p2ps = list(ip.ip_network(f"10.{o}.0.32/27").subnets(new_prefix=30))
    l3 = [(D1, "Gi0/2", D2, "Gi0/2"), (D1, "Gi1/1", E1, "Gi0/1"), (D2, "Gi1/1", E1, "Gi0/2"),
          (D1, "Gi1/2", E2, "Gi0/1"), (D2, "Gi1/2", E2, "Gi0/2"), (E1, "Gi0/3", E2, "Gi0/3")]
    for i, (a, pa, b, pb) in enumerate(l3, start=1):
        lid = f"{site}-L3-0{i}"
        lt = "L3 routed, OSPF area 0 + iBGP EDGE01-EDGE02" if "EDGE" in a else "L3 routed, OSPF area 0"
        p2p(site, lid, a, pa, b, pb, str(p2ps[i - 1]), f"{v6}:f00{i}::/64", lt, O1, f"P2P {lid}")

    # ---- Endpoint đại diện ----
    eps = [(A1, "Gi1/0", "PC10", 10), (A1, "Gi1/1", "PC20", 20), (A1, "Gi1/2", "PC40", 40),
           (A2, "Gi1/0", "PC30", 30), (A2, "Gi1/1", "IOT50", 50), (A2, "Gi1/2", "PHONE60", 60)]
    if site == "HQ":
        eps += [(A1, "Gi1/3", "SRV01", 70), (A2, "Gi1/3", "SRV02", 70), (A1, "Gi2/0", "AUTO01", 99)]
    for i, (sw, port, name, v) in enumerate(eps, start=1):
        owner = O4 if "SRV" in name else (O5 if "AUTO" in name else O2)
        link(f"{site}-ACC-{i:02d}", sw, port, h(site, name), "eth0", "Access port", str(v), owner=owner)
    if site == "HQ":
        for i, r in enumerate(("SPINE01", "SPINE02", "LEAF01", "LEAF02")):
            link(f"HQ-OOB-0{i + 1}", A2, f"Gi2/{i}", h("HQ", r), "Management1", "OOB mgmt access port", "99", owner=O3)

    # ---- WAN: EDGE01 -> ISP-A, EDGE02 -> ISP-B ----
    for edge, isp in ((E1, ISPA), (E2, ISPB)):
        base = ip.ip_network(ISP_V4[isp])
        n4 = list(base.subnets(new_prefix=30))[ISP_IDX[site]]
        n6 = f"{ISP_V6[isp]}:{ISP_IDX[site] + 1}::/64"
        lid = f"{site}-WAN-{'A' if isp == ISPA else 'B'}"
        link(lid, isp, ISP_PORT[site], edge, "Gi0/0", "L3 eBGP edge-ISP (underlay IPsec, NAT outside)", "", str(n4), n6, O3)
        prow(site, "-", f"WAN {lid} (ISP side)", str(n4), n6, "", "", isp, ISP_PORT[site],
             f"{off(n4, 1)}/30", f"{ip.ip_network(n6).network_address + 1}/64", owner=O3)
        prow(site, "-", f"WAN {lid} (edge, NAT outside)", str(n4), n6, "", "", edge, "Gi0/0",
             f"{off(n4, 2)}/30", f"{ip.ip_network(n6).network_address + 2}/64", owner=O3)

# ---- ISP core + Internet giả lập ----
p2p("ISP", "ISP-01", ISPA, "Gi0/3", ISPB, "Gi0/3", "203.0.113.0/30", "2001:db8:a:ff::/64",
    "L3 eBGP ISP-A(65100)–ISP-B(65200)", O3, "Inter-ISP")
link("ISP-02", ISPA, "Gi0/4", INET, "eth0", "L3 Internet server giả lập", "", "203.0.113.16/28", "2001:db8:a:100::/64", O3)
prow("ISP", "-", "Internet giả lập", "203.0.113.16/28", "2001:db8:a:100::/64", "203.0.113.17", "2001:db8:a:100::1",
     ISPA, "Gi0/4", "203.0.113.17/28", "2001:db8:a:100::1/64", owner=O3)
prow("ISP", "-", "Internet giả lập", "203.0.113.16/28", "2001:db8:a:100::/64", "203.0.113.17", "2001:db8:a:100::1",
     INET, "eth0", "203.0.113.20/28", "2001:db8:a:100::20/64", owner=O3)

# ---- Overlay IPsec (logical), transit 10.255.0.0/16 ----
tun = list(ip.ip_network("10.255.1.0/24").subnets(new_prefix=30))
overlay = [("TUN-HQHN-A", h("HQ", "EDGE01"), "Tunnel1", h("HN", "EDGE01"), "Tunnel1", "qua ISP-A, primary"),
           ("TUN-HQHN-B", h("HQ", "EDGE02"), "Tunnel1", h("HN", "EDGE02"), "Tunnel1", "qua ISP-B, backup"),
           ("TUN-HQDN-A", h("HQ", "EDGE01"), "Tunnel2", h("DN", "EDGE01"), "Tunnel1", "qua ISP-A, primary"),
           ("TUN-HQDN-B", h("HQ", "EDGE02"), "Tunnel2", h("DN", "EDGE02"), "Tunnel1", "qua ISP-B, backup")]
for i, (lid, a, pa, b, pb, note) in enumerate(overlay):
    p2p("WAN", lid, a, pa, b, pb, str(tun[i]), f"2001:db8:ff:{i + 1}::/64",
        f"Overlay IPsec (logical) {note}; eBGP over tunnel", O3, f"Tunnel {lid}")

# ---- Data Center EVPN-VXLAN tại HQ (prefix thuộc 10.10.200.0/21) ----
S1, S2, L1, L2 = (h("HQ", r) for r in ("SPINE01", "SPINE02", "LEAF01", "LEAF02"))
for k, dev in enumerate((S1, S2, L1, L2), start=1):
    prow("HQ-DC", "-", "DC Loopback0 (router-id/BGP EVPN)", "10.10.200.0/27", "2001:db8:10:d0ff::/64", "", "",
         dev, "Loopback0", f"10.10.200.{k}/32", f"2001:db8:10:d0ff::{k}/128", owner=f"{O1} (underlay)")
for k, dev in ((33, L1), (34, L2)):
    prow("HQ-DC", "-", "DC Loopback1 (VTEP source)", "10.10.200.32/27", "", "", "", dev, "Loopback1",
         f"10.10.200.{k}/32", "", owner=f"{O3} (EVPN)")
fab = list(ip.ip_network("10.10.201.0/28").subnets(new_prefix=31))
fabric = [(S1, "Ethernet1", L1, "Ethernet1"), (S1, "Ethernet2", L2, "Ethernet1"),
          (S2, "Ethernet1", L1, "Ethernet2"), (S2, "Ethernet2", L2, "Ethernet2")]
for i, (a, pa, b, pb) in enumerate(fabric):
    p2p("HQ-DC", f"DC-FAB-0{i + 1}", a, pa, b, pb, str(fab[i]), "",
        "L3 fabric underlay /31, OSPF DC (IPv4-only)", f"{O1} (underlay)", "DC fabric P2P", slash31=True)
bnd = [("DC-BND-01", h("HQ", "DIST01"), "Gi1/3", L1, "Ethernet3", "10.10.201.16/30", "2001:db8:10:d001::/64"),
       ("DC-BND-02", h("HQ", "DIST02"), "Gi1/3", L2, "Ethernet3", "10.10.201.20/30", "2001:db8:10:d002::/64")]
for lid, a, pa, b, pb, n4, n6 in bnd:
    p2p("HQ-DC", lid, a, pa, b, pb, n4, n6, "L3 routed boundary HQ campus–DC border leaf", O1, "DC boundary")
tenant = [(110, "DC_APP", 10110, "10.10.204.0/24", "2001:db8:10:d110::/64"),
          (120, "DC_DB", 10120, "10.10.205.0/24", "2001:db8:10:d120::/64")]
for v, name, vni, n4, n6 in tenant:
    n = ip.ip_network(n4)
    for dev in (L1, L2):
        prow("HQ-DC", v, f"{name} VNI {vni}, VRF TENANT1 (L3VNI 50001), anycast GW", n4, n6, off(n, 1),
             f"{ip.ip_network(n6).network_address + 1}", dev, f"Vlan{v}", f"{off(n, 1)}/24 (anycast)",
             f"{ip.ip_network(n6).network_address + 1}/64 (anycast)", owner=f"{O3} (EVPN)")
for i, (leaf, port) in enumerate(((L1, "Ethernet4"), (L2, "Ethernet4")), start=1):
    host = h("HQ", f"DCHOST0{i}")
    link(f"DC-ACC-0{i}", leaf, port, host, "eth0", "Access port VLAN 110 (VNI 10110)", "110", owner=O3)
    prow("HQ-DC", 110, "DC_APP host (test L2 VNI qua 2 leaf)", "10.10.204.0/24", "2001:db8:10:d110::/64",
         "10.10.204.1", "2001:db8:10:d110::1", host, "eth0", f"10.10.204.{10 + i}/24",
         f"2001:db8:10:d110::{10 + i}/64", owner=O3)


# ============================ KIỂM TRA ============================
def check():
    errs = []
    nets = {}
    for r in plan:
        for col in ("ipv4_subnet", "ipv6_prefix"):
            s = r[col]
            if s and s != "-":
                nets.setdefault(ip.ip_network(s), set()).add(r["purpose"])
    lst = sorted(nets, key=lambda n: (n.version, int(n.network_address), n.prefixlen))
    for i, a in enumerate(lst):
        for b in lst[i + 1:]:
            if a.version == b.version and a.overlaps(b):
                errs.append(f"OVERLAP {a} {nets[a]} <-> {b} {nets[b]}")
    seen = {}
    for r in plan:
        for col in ("device_ipv4", "device_ipv6"):
            a = r[col].split(" ")[0]
            if a and a != "-":
                key = a.split("/")[0]
                if "anycast" in r[col]:
                    key += "@anycast"
                if key in seen and seen[key] != (r["device"], r["interface"]) and "anycast" not in key:
                    errs.append(f"DUP IP {a}: {seen[key]} & {(r['device'], r['interface'])}")
                seen[key] = (r["device"], r["interface"])
                if r[col] and "anycast" not in r[col]:
                    iface = ip.ip_interface(a)
                    sub = r["ipv4_subnet"] if col == "device_ipv4" else r["ipv6_prefix"]
                    if sub and sub != "-" and "Loopback" not in r["interface"] and iface not in ip.ip_network(sub) and iface.ip not in ip.ip_network(sub):
                        errs.append(f"IP {a} ngoài subnet {sub} ({r['device']})")
    ports = {}
    for lk in links:
        for d, p in ((lk["device_a"], lk["port_a"]), (lk["device_b"], lk["port_b"])):
            if lk["link_id"].startswith("TUN"):
                continue
            if (d, p) in ports:
                errs.append(f"PORT dùng 2 lần {d} {p}: {ports[(d, p)]} & {lk['link_id']}")
            ports[(d, p)] = lk["link_id"]
    return errs


errs = check()
if errs:
    print("\n".join(errs), file=sys.stderr)
    sys.exit(1)

with open(ROOT / "ip-plan.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(plan[0]))
    w.writeheader()
    w.writerows(plan)
with open(ROOT / "link-map.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(links[0]))
    w.writeheader()
    w.writerows(links)
print(f"OK: {len(plan)} dòng ip-plan, {len(links)} link; không overlap/trùng IP/trùng port.")
