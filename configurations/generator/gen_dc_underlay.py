#!/usr/bin/env python3
"""Người 1: underlay OSPF của fabric DC và biên HQ–DC, chạy trên IOSv thay cho vEOS.

vEOS không chạy được trên host 16 GB (CAP-RAM), nhưng underlay chỉ là OSPF trên link /31
và loopback nên kiểm chứng được trên IOSv (768 MiB/node). EVPN/VXLAN vẫn là phần của
Người 3 trên vEOS. Địa chỉ đọc từ design/ip-plan.csv và link-map.csv; không sửa tay output.

    python3 configurations/generator/gen_dc_underlay.py [--check]
"""
import argparse
import csv
import ipaddress as ip
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "configurations/dc-underlay-iosv"
FABRIC = ["TVI-HQ-SPINE01", "TVI-HQ-SPINE02", "TVI-HQ-LEAF01", "TVI-HQ-LEAF02"]
STUB = "TVI-HQ-DIST01"                     # địa chỉ lấy từ DIST01 thật
PID, VRF_PID, AREA_BND = 200, 210, 1
HELLO, DEAD = 1, 3                         # phát hiện mất neighbor ≤ 3 s (vEOS sẽ dùng BFD)
TENANT = {110: "10.10.204.1/24", 120: "10.10.205.1/24"}


def iosv(port):
    """Ethernet1 -> Gi0/0 ... (IOSv không có Ethernet)."""
    return "GigabitEthernet0/%d" % (int(port.replace("Ethernet", "")) - 1)


def load():
    plan = {}
    for r in csv.DictReader((ROOT / "design/ip-plan.csv").open(encoding="utf-8")):
        if r["device"] and r["interface"]:
            plan[(r["device"], r["interface"])] = r
    links = list(csv.DictReader((ROOT / "design/link-map.csv").open(encoding="utf-8")))
    return plan, links


def mask(cidr):
    i = ip.ip_interface(cidr)
    return f"{i.ip} {i.netmask}"


def build():
    plan, links = load()
    files, wiring = {}, []
    eos = {n: (ROOT / f"configurations/dc/{n}_intended.cfg") for n in FABRIC}
    for name in FABRIC:
        lo0, lo1 = plan[(name, "Loopback0")], plan.get((name, "Loopback1"))
        L = ["! " + "=" * 70, f"! {name} - UNDERLAY OSPF DC tren IOSv (Nguoi 1)",
             "! Sinh boi configurations/generator/gen_dc_underlay.py - khong sua tay",
             "! Thay vEOS do thieu RAM; chi underlay + bien. EVPN/VXLAN: configurations/dc/ (Nguoi 3).",
             "! " + "=" * 70,
             f"hostname {name}", "no ip domain lookup", "ip cef", "!",
             "interface Loopback0", " description ROUTER-ID", f" ip address {mask(lo0['device_ipv4'])}", f" ip ospf {PID} area 0", "!"]
        if lo1:
            L += ["interface Loopback1", " description VTEP SOURCE (vEOS dung cho VXLAN)",
                  f" ip address {mask(lo1['device_ipv4'])}", f" ip ospf {PID} area 0", "!"]
        active = []
        for lk in links:
            if not lk["link_id"].startswith("DC-FAB") or name not in (lk["device_a"], lk["device_b"]):
                continue
            me, peer = (("a", "b") if lk["device_a"] == name else ("b", "a"))
            port = iosv(lk[f"port_{me}"])
            addr = plan[(name, lk[f"port_{me}"])]["device_ipv4"]
            wiring.append((lk["device_a"], iosv(lk["port_a"]), lk["device_b"], iosv(lk["port_b"])))
            active.append(port)
            L += [f"interface {port}", f" description {lk['link_id']} to {lk[f'device_{peer}']} {iosv(lk[f'port_{peer}'])}",
                  f" ip address {mask(addr)}", " ip ospf network point-to-point",
                  f" ip ospf hello-interval {HELLO}", f" ip ospf dead-interval {DEAD}",
                  f" ip ospf {PID} area 0", " no shutdown", "!"]
        L += [f"router ospf {PID}", f" router-id {ip.ip_interface(lo0['device_ipv4']).ip}",
              " auto-cost reference-bandwidth 100000", " passive-interface default",
              *[f" no passive-interface {p}" for p in active], " maximum-paths 4", "!"]
        if name.startswith("TVI-HQ-LEAF"):
            bnd = next(lk for lk in links if lk["link_id"].startswith("DC-BND") and lk["device_b"] == name)
            port = iosv(bnd["port_b"])
            rid = re.search(rf"router ospf {VRF_PID} vrf \S+\n\s+router-id (\S+)", eos[name].read_text()).group(1)
            L += ["! ---- Bien VRF TENANT1 <-> campus (N1.4): OSPF area 1 NSSA ----",
                  "vrf definition TENANT1", " address-family ipv4", " exit-address-family", "!",
                  f"interface {port}", f" description {bnd['link_id']} to {bnd['device_a']} {bnd['port_a']} (VRF TENANT1)",
                  " vrf forwarding TENANT1", f" ip address {mask(plan[(name, bnd['port_b'])]['device_ipv4'])}",
                  " ip ospf network point-to-point", " no shutdown", "!"]
            for vid, gw in TENANT.items():
                L += [f"interface Loopback{vid}", f" description TENANT VLAN {vid} anycast GW (thay SVI VXLAN)",
                      " vrf forwarding TENANT1", f" ip address {mask(gw)}", "!"]
            L += ["ip prefix-list PL-DC-TENANT seq 5 permit 10.10.204.0/22 le 24", "!",
                  "route-map RM-DC-TENANT-OUT permit 10", " match ip address prefix-list PL-DC-TENANT", "!",
                  f"router ospf {VRF_PID} vrf TENANT1", f" router-id {rid}", " passive-interface default",
                  f" no passive-interface {port}", f" network {plan[(name, bnd['port_b'])]['device_ipv4'].split('/')[0]} 0.0.0.0 area {AREA_BND}",
                  f" area {AREA_BND} nssa", " redistribute connected subnets route-map RM-DC-TENANT-OUT", "!"]
        files[f"{name}.cfg"] = "\n".join(L + ["end"]) + "\n"
    # DIST01 stub: lấy đúng địa chỉ thật, chỉ phần cần cho biên.
    bnd = next(lk for lk in links if lk["link_id"] == "DC-BND-01")
    lo0 = plan[(STUB, "Loopback0")]
    files[f"{STUB}-STUB.cfg"] = "\n".join([
        "! " + "=" * 70, f"! {STUB} (ban sao IOSvL2 trong project N1-DC-underlay) - BIEN DC (Nguoi 1)",
        "! Sinh boi configurations/generator/gen_dc_underlay.py - khong sua tay",
        "! Kiem tra cu phap NSSA tren IOSvL2 (rui ro R4) truoc khi dua vao DIST that trong N2-dev.",
        "! " + "=" * 70,
        f"hostname {STUB}-STUB", "no ip domain lookup", "ip routing", "ip cef", "!",
        "interface Loopback0", f" ip address {mask(lo0['device_ipv4'])}", " ip ospf 10 area 0", "!",
        f"interface {bnd['port_a'].replace('Gi', 'GigabitEthernet')}", f" description {bnd['link_id']} to {bnd['device_b']} Gi0/2",
        " no switchport", f" ip address {mask(plan[(STUB, bnd['port_a'])]['device_ipv4'])}",
        " ip ospf network point-to-point", f" ip ospf 10 area {AREA_BND}", " no shutdown", "!",
        "router ospf 10", f" router-id {ip.ip_interface(lo0['device_ipv4']).ip}",
        f" area {AREA_BND} nssa no-summary", " summary-address 10.10.204.0 255.255.252.0", "!", "end", ""])
    for name, text in files.items():
        if not text.isascii():
            raise SystemExit(f"{name}: ký tự ngoài ASCII")
    return files, sorted(set(wiring)) + [(STUB + "-STUB", "GigabitEthernet1/3", "TVI-HQ-LEAF01", "GigabitEthernet0/2")]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    files, wiring = build()
    a = ap.parse_args()
    stale = [n for n, t in files.items() if not (OUT / n).exists() or (OUT / n).read_text() != t]
    if not a.check:
        OUT.mkdir(parents=True, exist_ok=True)
        for n in stale:
            (OUT / n).write_text(files[n])
    print(f"{len(files)} file, {len(stale)} {'lệch' if a.check else 'đã ghi'}; dây: " +
          "; ".join(f"{a} {b} - {c} {d}" for a, b, c, d in wiring))
    return 1 if a.check and stale else 0


if __name__ == "__main__":
    sys.exit(main())
