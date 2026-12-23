#!/usr/bin/env python3
"""Validate allocations and model campus expansion and availability."""
import argparse
import csv
import ipaddress as ip
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITES = {"HQ": 10, "HN": 20, "DN": 30}
FOLDER = {"HQ": "hq", "HN": "hanoi", "DN": "danang"}
CORP, GUEST, VOICE, IOT = (10, 20, 30), (40,), (60,), (50, 150, 151, 152)
INFRA = 20


USERS_2026 = {"HQ": 1700, "HN": 1100, "DN": 1200}
USERS_2030 = {"HQ": 4250, "HN": 2750, "DN": 3000}
IOT_2026 = {"HQ": 2000, "HN": 4000, "DN": 4000}
IOT_2030 = {"HQ": 4000, "HN": 8000, "DN": 8000}
PHONE_PER_USER, GUEST_PER_USER = 1.0, 0.25
GROWTH = 0.30


EXPANSION = [
    (11, "EXEC_FINANCE_2", 21, "CORP"), (21, "RND_ENGINEERING_2", 21, "CORP"),
    (31, "LOGISTICS_OPS_2", 21, "CORP"), (61, "VOICE_2", 20, "VOICE"),
    (41, "GUEST_2", 21, "GUEST"), (98, "AP_MGMT", 24, "AP"),
]


MTBF = {"switch": 200_000, "router": 150_000, "link": 500_000}
MTTR = {"switch": 4, "router": 4, "link": 8}
ISP_SLA = 0.999
HOURS = 8760


def plan():
    rows = list(csv.DictReader((ROOT / "design/addressing/ip-plan.csv").open(encoding="utf-8")))
    vlan = {}
    for r in rows:
        if r["site"] in SITES and r["vlan_id"].isdigit() and r["device"].endswith("DIST01"):
            vlan[(r["site"], int(r["vlan_id"]))] = r
    return rows, vlan


def usable(net):
    return ip.ip_network(net).num_addresses - 2 - INFRA


def checks(rows, vlan):
    """Check disjoint allocations, site boundaries and saved SVI addresses."""
    errs, nets = [], {}
    for r in rows:
        try:
            n = ip.ip_network(r["ipv4_subnet"])
        except ValueError:
            continue
        key = (r["site"], r["vlan_id"], r["purpose"].split()[0])
        nets.setdefault(str(n), key)
    items = sorted(((ip.ip_network(k), v) for k, v in nets.items()), key=lambda x: (x[0].network_address, x[0].prefixlen))
    for i, (a, ka) in enumerate(items):
        for b, kb in items[i + 1:]:
            if a.overlaps(b) and not (a.prefixlen < b.prefixlen and ka[2].startswith("Loopback")):
                if a != b:
                    errs.append(f"Overlap {a} ({ka}) and {b} ({kb})")
    for (s, v), r in vlan.items():
        if not ip.ip_network(r["ipv4_subnet"]).subnet_of(ip.ip_network(f"10.{SITES[s]}.0.0/16")):
            errs.append(f"{s} VLAN {v} outside site /16")
    seen = 0
    for s, folder in FOLDER.items():
        for d in ("DIST01", "DIST02"):
            p = ROOT / f"configurations/devices/{folder}/TVI-{s}-{d}_startup.cfg"
            if not p.exists():
                errs.append(f"Missing {p.name}")
                continue
            cfg = dict(re.findall(r"^interface (Vlan\d+)\n(?: .*\n)*? ip address (\S+ \S+)", p.read_text(), re.M))
            for r in rows:
                if r["device"] == f"TVI-{s}-{d}" and r["interface"].startswith("Vlan"):
                    want = ip.ip_interface(r["device_ipv4"])
                    got = cfg.get(r["interface"])
                    seen += 1
                    if not got or ip.ip_interface(got.replace(" ", "/")) != want:
                        errs.append(f"TVI-{s}-{d} {r['interface']}: plan {want}, startup {got}")
    return errs, seen


def expansion(vlan):
    out, errs = {}, []
    for s, o in SITES.items():
        free = [ip.ip_network(f"10.{o}.128.0/17")]
        used = [ip.ip_network(r["ipv4_subnet"]) for (a, _), r in vlan.items() if a == s]
        for vid, name, plen, zone in EXPANSION:
            for i, blk in enumerate(free):
                if blk.prefixlen <= plen:
                    net = next(blk.subnets(new_prefix=plen))
                    free[i:i + 1] = list(blk.address_exclude(net))
                    free.sort(key=lambda n: (n.network_address, n.prefixlen))
                    break
            if any(net.overlaps(u) for u in used) or (s, vid) in vlan:
                errs.append(f"{s} VLAN {vid} {net} trùng")
            used.append(net)
            out[(s, vid)] = (name, net, zone)
        out[(s, "free")] = sorted(free, key=lambda n: n.network_address)
    return out, errs


def f(n):
    """Format thousands."""
    return f"{n:,}"


def need(n):
    return math.ceil(n * (1 + GROWTH))


def capacity_md(vlan, exp, t01, seen):
    zone_cap = lambda s, ids: sum(usable(vlan[(s, v)]["ipv4_subnet"]) for v in ids if (s, v) in vlan)
    exp_cap = lambda s, z: sum(n.num_addresses - 2 - INFRA for (a, v), x in exp.items() if a == s and v != "free"
                               for name, n, zone in [x] if zone == z)
    L = ["# Campus capacity", "", "Each subnet reserves its first 20 usable addresses for infrastructure. The model assumes one phone per user, guest demand at 25% of users and 30% spare capacity for users, voice and guests. IoT uses dedicated pools.", "",
         "## Current allocations", "", "| Site | Users | With reserve | Corporate capacity | Phones required | Voice capacity | Guest demand | Guest capacity | IoT | IoT capacity |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    tot, short = [0] * 9, []
    for s in SITES:
        u, i_ = USERS_2026[s], IOT_2026[s]
        vals = [u, need(u), zone_cap(s, CORP), need(u * PHONE_PER_USER), zone_cap(s, VOICE),
                need(u * GUEST_PER_USER), zone_cap(s, GUEST), i_, zone_cap(s, IOT)]
        tot = [a + b for a, b in zip(tot, vals)]
        L.append(f"| {s} | " + " | ".join(f(x) for x in vals) + " |")
        for label, raw, cap in (("users", u, vals[2]), ("phones", u * PHONE_PER_USER, vals[4]),
                                ("guests", u * GUEST_PER_USER, vals[6]), ("IoT", i_, vals[8])):
            if cap < raw:
                short.append(f"{s}: {label} need {f(math.ceil(raw))}, current capacity {f(cap)} — **shortfall**")
            elif cap < need(raw):
                short.append(f"{s}: {label} current load ({f(math.ceil(raw))}/{f(cap)}) below the 30% reserve")
    L.append("| **Total** | " + " | ".join(f"**{f(x)}**" for x in tot) + " |")
    L += ["", "### Capacity gaps", ""] + ([f"- {x}" for x in short] or ["None."])
    L += ["", "## 2030 expansion", "", "Allocate new VLANs from each site's reserved upper /17. Existing WAN summaries remain valid.", "",
          "| VLAN | Purpose | HQ | Hanoi | Da Nang | Usable per site |", "|---:|---|---|---|---|---:|"]
    for vid, name, plen, _ in EXPANSION:
        L.append(f"| {vid} | {name} | " + " | ".join(str(exp[(s, vid)][1]) for s in SITES)
                 + f" | {f(2 ** (32 - plen) - 2 - INFRA)} |")
    L += ["", "| Site | Users | With reserve | Corporate capacity | Phones required | Voice capacity | IoT | IoT pool | Free blocks |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    ok = True
    for s, o in SITES.items():
        u, i_ = USERS_2030[s], IOT_2030[s]
        corp = zone_cap(s, CORP) + exp_cap(s, "CORP")
        voice = zone_cap(s, VOICE) + exp_cap(s, "VOICE")
        iot_pool = (ip.ip_network(f"10.{o}.64.0/18").num_addresses // 2048) * (2048 - 2 - INFRA)
        ok &= corp >= need(u) and voice >= need(u) and iot_pool >= i_
        free = ", ".join(str(n) for n in exp[(s, "free")][:3])
        L.append(f"| {s} | {f(u)} | {f(need(u))} | {f(corp)} | {f(need(u))} | {f(voice)} | {f(i_)} | {f(iot_pool)} | {free} |")
    L += ["", f"Projected capacity meets the modeled totals: {ok}.",
          "Before activating an expansion VLAN, update the generator, trunks, gateways, DHCP pools and policy rules.", "",
          "## Address checks", "", f"Checked {seen} SVI addresses against six distribution exports."]
    L += [f"- {error}" for error in t01] or ["No subnet or interface conflicts detected."]
    return "\n".join(L + [""]), ok


def avail(name):
    return MTBF[name] / (MTBF[name] + MTTR[name])


def par(a, n=2):
    return 1 - (1 - a) ** n


def downtime(a):
    m = (1 - a) * HOURS * 60
    if m >= 1:
        return f"{m:.1f} min/year"
    return f"{m * 60:.2g} s/year" if m * 60 >= 0.01 else "< 0.01 s/year"


def availability_md():
    sw, rt, ln = avail("switch"), avail("router"), avail("link")
    pct = lambda a: "> 99.99999%" if a > 0.9999999 else f"{a * 100:.6f}%"
    core = par(sw) * par(ln)
    uplink = par(ln)
    wan = par(rt * ISP_SLA * ln)
    site = core * uplink * par(ln) * wan
    endpoint = sw * ln * site
    dc = par(sw) * par(sw)
    rows = [("Switch", sw), ("Router", rt), ("Link", ln), ("Single ISP", ISP_SLA),
            ("Distribution pair and LACP", core), ("Dual WAN", wan),
            ("Access uplink to Internet", site), ("Single-homed workstation", endpoint),
            ("Dual-homed fabric", dc)]
    return "\n".join([
        "# Backbone capacity and availability", "",
        "Each access switch serves 48 gigabit ports over two 10 Gbps uplinks. "
        "Oversubscription rises from 2.4 to 4.8 when spanning tree blocks one link. "
        "Two 40 Gbps links form the distribution port channel. The proposed leaf layer "
        "uses four 40 Gbps uplinks per leaf for 480 Gbps of server capacity.", "",
        "These are design estimates. GNS3 does not reproduce physical link speeds. "
        "Availability assumes independent failures. A component contributes MTBF / (MTBF + MTTR). "
        "Series paths multiply availability and redundant pairs multiply failure probabilities.", "",
        "| Component | Availability | Annual downtime |", "|---|---:|---:|",
        *[f"| {name} | {pct(a)} | {downtime(a)} |" for name, a in rows], "",
        f"A 99.99% target allows {0.0001 * HOURS * 60:.2f} minutes of downtime per year. "
        "A single access switch or endpoint link can still interrupt service. "
        "Shared power, software faults and convergence delays are outside this model.", ""])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    rows, vlan = plan()
    t01, seen = checks(rows, vlan)
    exp, e2 = expansion(vlan)
    cap, ok = capacity_md(vlan, exp, t01 + e2, seen)
    files = {"design/capacity/capacity-2030.md": cap, "design/capacity/backbone-availability.md": availability_md()}
    stale = [p for p, t in files.items() if not (ROOT / p).exists() or (ROOT / p).read_text(encoding="utf-8") != t]
    if not a.check:
        for p in stale:
            (ROOT / p).write_text(files[p], encoding="utf-8")
    for e in t01 + e2:
        print("ERROR:", e)
    print(f"T01: {seen} SVI checks; overlap {'no' if not t01 else 'yes'}; capacity for 2030: {ok}")
    print(f"{len(files)} file, {len(stale)} {'stale' if a.check else 'written'}")
    return 1 if t01 or e2 or not ok or (a.check and stale) else 0


if __name__ == "__main__":
    sys.exit(main())
