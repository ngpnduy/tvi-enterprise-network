"""Draw the report figures from the agreed addressing (design/addressing/ip-plan.csv, design/addressing/link-map.csv).

Run: python docs/report-latex/figures/make_figures.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyBboxPatch, Rectangle

OUT = Path(__file__).parent
plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "pdf.fonttype": 42})

ROUTER, L3SW, L2SW, HOST = "#1f4e79", "#2e7d5b", "#8a6d1d", "#5b6470"
RED, BLUE, ORANGE, GREY = "#b3261e", "#1565c0", "#c75b00", "#666666"


def canvas(w, h):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)


def box(ax, x, y, text, fc, w=0.95, h=0.36, fs=7, tc="white", ec="none", lw=1, bold=True, z=5):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.05",
                                fc=fc, ec=ec, lw=lw, zorder=z))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=tc,
            fontweight="bold" if bold else "normal", zorder=z + 1, linespacing=1.15)


def zone(ax, x, y, w, h, label, fc="#f5f8fb", ec="#9db4c8", ls="-", fs=8, tc="#1f4e79"):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=1, ls=ls, zorder=0))
    ax.text(x + 0.07, y + h - 0.06, label, ha="left", va="top", fontsize=fs, color=tc, fontweight="bold", zorder=1)


def lab(ax, x, y, t, fs=6, c="#222222", z=4, ha="center", bg="white", rot=0, bold=False):
    ax.text(x, y, t, ha=ha, va="center", fontsize=fs, color=c, zorder=z, rotation=rot,
            fontweight="bold" if bold else "normal", linespacing=1.1,
            bbox=dict(fc=bg, ec="none", pad=0.6) if bg else None)


def link(ax, a, b, c="black", lw=1.1, ls="-", z=2, pa=None, pb=None, mid=None, ta=.24, tb=.24, tm=.5, fs=6, mc=None):
    ax.plot([a[0], b[0]], [a[1], b[1]], color=c, lw=lw, ls=ls, zorder=z)
    at = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    if pa:
        lab(ax, *at(ta), pa, fs)
    if pb:
        lab(ax, *at(1 - tb), pb, fs)
    if mid:
        lab(ax, *at(tm), mid, fs, mc or c)


def arrow(ax, x1, x2, y, text, c="#222222", ls="-", fs=6.6, above=0.075):
    ax.annotate("", xy=(x2, y), xytext=(x1, y), arrowprops=dict(arrowstyle="-|>", color=c, lw=1, ls=ls), zorder=3)
    ax.text((x1 + x2) / 2, y + above, text, ha="center", va="center", fontsize=fs, color=c, zorder=4,
            bbox=dict(fc="white", ec="none", pad=0.3))


# ---------------------------------------------------------------- logical
def logical():
    fig, ax = canvas(9.5, 6.0)
    zone(ax, 0.05, 4.95, 9.4, 1.0, "UNTRUSTED: Internet and providers", "#fdf3f2", "#d9a19c", tc=RED)
    A, B, I = (2.9, 5.52), (7.3, 5.52), (0.9, 5.4)
    for p, t in ((A, "ISP-A\nAS 65100"), (B, "ISP-B\nAS 65200")):
        ax.add_patch(Ellipse(p, 1.35, 0.44, fc="#7d8b99", ec="none", zorder=5))
        ax.text(*p, t, ha="center", va="center", color="white", fontsize=7.5, fontweight="bold", zorder=6)
    box(ax, *I, "INET-SRV01\n203.0.113.20", HOST, 1.15, 0.38)
    link(ax, I, A, mid="203.0.113.16/28", tm=.46)
    link(ax, A, B, mid="203.0.113.0/30", tm=.5)
    ax.plot([0.05, 9.45], [4.83, 4.83], color=RED, lw=1.4, ls=(0, (5, 3)), zorder=1)
    ax.text(9.42, 4.74, "Demarcation: provider port | TVI EDGE Gi0/0 (eBGP, NAT, WAN ACL, IPsec)", ha="right", va="center",
            fontsize=6.8, color=RED, fontweight="bold", bbox=dict(fc="white", ec="none", pad=0.5), zorder=4)

    sites = {
        "HN": (0.05, 2.45, "HANOI  AS 65020", "10.20.0.0/16  2001:db8:20::/48  OSPF 20", 1.72, 1.0),
        "HQ": (2.95, 3.6, "HEADQUARTERS (HCMC)  AS 65010", "10.10.0.0/16  2001:db8:10::/48  OSPF 10", 4.5, 5.45),
        "DN": (7.0, 2.45, "DA NANG  AS 65030", "10.30.0.0/16  2001:db8:30::/48  OSPF 30", 7.6, 8.85),
    }
    e = {}
    wan = {"HN": (".6", ".6"), "HQ": (".2", ".2"), "DN": (".10", ".10")}
    y1, y2, yd = 4.12, 3.42, 2.72
    for s, (x, w, name, net, x1, x2) in sites.items():
        zone(ax, x, 0.42, w, 4.2, "", "#f5f8fb")
        ax.text(x + 0.07, 4.53, name, fontsize=7.6, fontweight="bold", color="#1f4e79", va="center", zorder=4, bbox=dict(fc="#f5f8fb", ec="none", pad=0.8))
        e[s] = ((x1, y1), (x2, y2))
        box(ax, x1, y1, f"EDGE01\nLo0 10.{ {'HQ':10,'HN':20,'DN':30}[s] }.0.3", ROUTER, 0.9, 0.34, 6.4)
        box(ax, x2, y2, f"EDGE02\nLo0 10.{ {'HQ':10,'HN':20,'DN':30}[s] }.0.4", ROUTER, 0.9, 0.34, 6.4)
        link(ax, (x1, y1), A, c="#333333", pa=f"192.0.2{wan[s][0]}/30", ta=(5.09 - y1) / (A[1] - y1), fs=5.8)
        link(ax, (x2, y2), B, c="#333333", pa=f"198.51.100{wan[s][1]}/30", ta=(5.09 - y2) / (B[1] - y2), fs=5.8)
        d1, d2 = (x + 0.62, yd), (x + w - 0.62, yd)
        if s == "HQ":
            d1, d2 = (x + 0.85, yd), (x + w - 0.85, yd)
        for d in (d1, d2):
            link(ax, (x1, y1), d, c=L3SW, lw=0.9)
            link(ax, (x2, y2), d, c=L3SW, lw=0.9)
        link(ax, d1, d2, c=L2SW, lw=2.4)
        lab(ax, (d1[0] + d2[0]) / 2, yd, "Po1 + L3", 5.8)
        box(ax, *d1, "DIST01", L3SW, 0.78, 0.26, 6.8)
        box(ax, *d2, "DIST02", L3SW, 0.78, 0.26, 6.8)
        ax.text(x + (1.22 if s == "HQ" else w / 2), 2.42, net, ha="center", fontsize=5.8, color="#333333", zorder=4, bbox=dict(fc="#f5f8fb", ec="none", pad=0.5))
        S = {"HQ": 10, "HN": 20, "DN": 30}[s]
        z = {"HQ": [("CORPORATE", "V10 10.10.20.0/23\nV20 10.10.4.0/22\nV30 10.10.22.0/24", "#dbe9f6"),
                    ("VOICE", "V60 10.10.8.0/21", "#e3f1e6"),
                    ("GUEST", "V40 10.10.16.0/22", "#fde7d6"),
                    ("IOT", "V50 10.10.64.0/21\nV150 10.10.72.0/21", "#f3e6f7"),
                    ("MANAGEMENT", "V99 10.10.1.0/25", "#e9ecef"),
                    ("SERVERS", "V70 10.10.2.0/25", "#fff3c4")],
             "HN": [("CORPORATE", "V10 10.20.14.0/25\nV20 10.20.8.0/23\nV30 10.20.10.0/23", "#dbe9f6"),
                    ("VOICE", "V60 10.20.4.0/22", "#e3f1e6"),
                    ("GUEST", "V40 10.20.12.0/23", "#fde7d6"),
                    ("IOT", "V50, 150-152\n10.20.64.0/19", "#f3e6f7"),
                    ("MANAGEMENT", "V99 10.20.1.0/25", "#e9ecef")],
             "DN": [("CORPORATE", "V10 10.30.15.0/25\nV20 10.30.14.0/24\nV30 10.30.4.0/22", "#dbe9f6"),
                    ("VOICE", "V60 10.30.8.0/22", "#e3f1e6"),
                    ("GUEST", "V40 10.30.12.0/23", "#fde7d6"),
                    ("IOT", "V50, 150-152\n10.30.64.0/19", "#f3e6f7"),
                    ("MANAGEMENT", "V99 10.30.1.0/25", "#e9ecef")]}[s]
        cw = 1.14
        for i, (n, t, fc) in enumerate(z):
            cx = x + 0.06 + (i % 2) * (cw + 0.05)
            cy = 1.72 - (i // 2) * 0.61
            ax.add_patch(Rectangle((cx, cy), cw, 0.56, fc=fc, ec="#8a8a8a", lw=0.7, zorder=3))
            ax.text(cx + cw / 2, cy + 0.49, n, ha="center", va="center", fontsize=5.8, fontweight="bold", zorder=4)
            ax.text(cx + cw / 2, cy + 0.21, t, ha="center", va="center", fontsize=5.7, zorder=4, linespacing=1.05)
        if s == "HQ":
            dx = x + 2.45
            ax.add_patch(Rectangle((dx, 0.5), 1.09, 1.78, fc="#e0f2f1", ec="#2e7d5b", lw=0.9, zorder=3))
            ax.text(dx + 0.545, 1.4, "DATA CENTRE\nAS 65040 (iBGP)\n2 spine + 2 leaf\nEVPN-VXLAN\nVRF TENANT1\nVNI 10110, 10120\nL3VNI 50001\n10.10.204.0/22\nOSPF area 1 NSSA", ha="center", va="center",
                    fontsize=6, zorder=4, linespacing=1.25)
            link(ax, d1, (dx + 0.35, 2.28), c="#2e7d5b", lw=0.9)
            link(ax, d2, (dx + 0.75, 2.28), c="#2e7d5b", lw=0.9)
    hq, hn, dn = e["HQ"], e["HN"], e["DN"]
    for a, b, t, c, tm in ((hn[0], hq[0], "Tunnel A  10.255.1.0/30  LP 200", BLUE, .52), (hn[1], hq[1], "Tunnel B  10.255.1.4/30  LP 150", ORANGE, .40),
                           (hq[0], dn[0], "Tunnel A  10.255.1.8/30  LP 200", BLUE, .55), (hq[1], dn[1], "Tunnel B  10.255.1.12/30  LP 150", ORANGE, .50)):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=c, lw=2, ls=(0, (4, 2)), zorder=3)
        lab(ax, a[0] + (b[0] - a[0]) * tm, a[1] + 0.13, t, 5.9, c, z=6, bold=True)
    items = [("#333333", "-", 1.2, "Provider link (L3)"), (BLUE, "--", 2, "GRE/IPsec via ISP-A"), (ORANGE, "--", 2, "GRE/IPsec via ISP-B"),
             (L3SW, "-", 1.2, "Routed link (L3, OSPF)"), (L2SW, "-", 2.6, "802.1Q trunk (L2)")]
    for i, (c, ls, lw, t) in enumerate(items):
        x0 = 0.2 + i * 1.85
        ax.plot([x0, x0 + 0.35], [0.2, 0.2], color=c, ls=ls, lw=lw)
        ax.text(x0 + 0.42, 0.2, t, fontsize=6.6, va="center")
    save(fig, "logical_topology")


# ---------------------------------------------------------------- physical site
def site(s):
    S = {"HQ": 10, "HN": 20, "DN": 30}[s]
    n = {"HQ": 2, "HN": 6, "DN": 10}[s]
    p = {"HQ": "0/0", "HN": "0/1", "DN": "0/2"}[s]
    fig, ax = canvas(6.3, 6.9)
    zone(ax, 0.05, 6.22, 6.2, 0.63, "Provider side", "#fdf3f2", "#d9a19c", tc=RED, fs=7)
    zone(ax, 0.05, 4.62, 6.2, 1.52, "", fs=7)
    zone(ax, 0.05, 2.62, 6.2, 1.92, "Distribution (L2/L3)", "#f3f9f5", "#a7cbb8", fs=7, tc=L3SW)
    zone(ax, 0.05, 0.42, 6.2, 2.12, "Access (L2)", "#fbf8ee", "#d6c48b", fs=7, tc=L2SW)
    ia, ib = (1.75, 6.45), (4.55, 6.45)
    e1, e2, d1, d2, a1, a2 = (1.75, 5.35), (4.55, 5.35), (1.75, 3.42), (4.55, 3.42), (1.75, 1.72), (4.55, 1.72)
    box(ax, *ia, "ISPA-R01  AS 65100", "#7d8b99", 1.5, 0.27)
    box(ax, *ib, "ISPB-R01  AS 65200", "#7d8b99", 1.5, 0.27)
    link(ax, e1, ia, pa="Gi0/0", pb=f"Gi{p}", mid=f"192.0.2.{n-2}/30", ta=.31, tb=.20, tm=.56)
    link(ax, e2, ib, pa="Gi0/0", pb=f"Gi{p}", mid=f"198.51.100.{n-2}/30", ta=.31, tb=.20, tm=.56)
    ax.plot([0.05, 6.25], [6.18, 6.18], color=RED, lw=1.3, ls=(0, (5, 3)))
    ax.text(6.18, 6.07, "demarcation point", fontsize=6.2, color=RED, va="center", ha="right")
    ax.text(0.12, 6.0, "WAN edge (L3)", fontsize=7, color="#1f4e79", va="center", fontweight="bold")
    net = lambda o: f"10.{S}.0.{o}/30"
    link(ax, e1, e2, c=L3SW, pa="Gi0/3", pb="Gi0/3", ta=.30, tb=.30)
    lab(ax, 3.15, 5.47, f"L3-06  {net(52)}  iBGP", 6, L3SW, bg=None)
    link(ax, d1, e1, c=L3SW, pa="Gi1/1", pb="Gi0/1", mid=net(36), ta=.17, tb=.17, tm=.5)
    link(ax, d2, e1, c=L3SW, pa="Gi1/1", pb="Gi0/2", mid=net(40), ta=.17, tb=.17, tm=.32)
    link(ax, d1, e2, c=L3SW, pa="Gi1/2", pb="Gi0/1", mid=net(44), ta=.17, tb=.17, tm=.32)
    link(ax, d2, e2, c=L3SW, pa="Gi1/2", pb="Gi0/2", mid=net(48), ta=.17, tb=.17, tm=.5)
    ax.plot([d1[0], d2[0]], [3.52, 3.52], color=L2SW, lw=2.2, zorder=2)
    ax.plot([d1[0], d2[0]], [3.45, 3.45], color=L2SW, lw=2.2, zorder=2)
    lab(ax, 3.15, 3.60, "Gi0/0 + Gi0/1: Po1 LACP trunk", 6, L2SW, bg=None)
    ax.plot([d1[0], d2[0]], [3.28, 3.28], color=L3SW, lw=1.1, zorder=2)
    lab(ax, 3.15, 3.19, f"Gi0/2   L3-01  {net(32)}", 6, L3SW, bg=None)
    link(ax, d1, a1, c=L2SW, lw=2, pa="Gi0/3", pb="Gi0/0", ta=.24, tb=.24)
    link(ax, d2, a1, c=L2SW, lw=1.4, ls=(0, (3, 2)), pa="Gi0/3", pb="Gi0/1", ta=.22, tb=.22)
    link(ax, d1, a2, c=L2SW, lw=2, pa="Gi1/0", pb="Gi0/0", ta=.22, tb=.22)
    link(ax, d2, a2, c=L2SW, lw=1.4, ls=(0, (3, 2)), pa="Gi1/0", pb="Gi0/1", ta=.24, tb=.24)
    box(ax, *e1, f"TVI-{s}-EDGE01\nLo0 10.{S}.0.3", ROUTER, 1.3, 0.38)
    box(ax, *e2, f"TVI-{s}-EDGE02\nLo0 10.{S}.0.4", ROUTER, 1.3, 0.38)
    box(ax, *d1, f"TVI-{s}-DIST01\nLo0 10.{S}.0.1", L3SW, 1.3, 0.42)
    box(ax, *d2, f"TVI-{s}-DIST02\nLo0 10.{S}.0.2", L3SW, 1.3, 0.42)
    ax.text(0.12, 3.42, "Root 24576\nHSRP active\nSVI .2" + ("\n\nGi1/3: L3 to\nDC LEAF01" if s == "HQ" else ""), fontsize=6, va="center", color="#333333")
    ax.text(6.18, 3.42, "Root 28672\nHSRP standby\nSVI .3" + ("\n\nGi1/3: L3 to\nDC LEAF02" if s == "HQ" else ""), fontsize=6, va="center", ha="right", color="#333333")
    box(ax, *a1, f"TVI-{s}-ACC01\nV99 10.{S}.1.11", L2SW, 1.3, 0.38)
    box(ax, *a2, f"TVI-{s}-ACC02\nV99 10.{S}.1.12", L2SW, 1.3, 0.38)
    v = {"HQ": {10: "10.10.20.0/23", 20: "10.10.4.0/22", 40: "10.10.16.0/22", 30: "10.10.22.0/24", 50: "10.10.64.0/21", 60: "10.10.8.0/21"},
         "HN": {10: "10.20.14.0/25", 20: "10.20.8.0/23", 40: "10.20.12.0/23", 30: "10.20.10.0/23", 50: "10.20.64.0/21", 60: "10.20.4.0/22"},
         "DN": {10: "10.30.15.0/25", 20: "10.30.14.0/24", 40: "10.30.12.0/23", 30: "10.30.4.0/22", 50: "10.30.64.0/21", 60: "10.30.8.0/22"}}[s]
    h1 = [("PC10", "Gi1/0", f"V10\n{v[10]}"), ("PC20", "Gi1/1", f"V20\n{v[20]}"), ("PC40", "Gi1/2", f"V40\n{v[40]}")]
    h2 = [("PC30", "Gi1/0", f"V30\n{v[30]}"), ("IOT50", "Gi1/1", f"V50\n{v[50]}"), ("PHONE60", "Gi1/2", f"V60\n{v[60]}")]
    if s == "HQ":
        h1 += [("SRV01", "Gi1/3", "V70\n10.10.2.11/25")]
        h2 += [("SRV02", "Gi1/3", "V70\n10.10.2.12/25")]
    for sw, hs, x0, x1 in ((a1, h1, 0.42, 2.78), (a2, h2, 3.52, 5.88)):
        for i, (h, port, t) in enumerate(hs):
            x = x0 + (x1 - x0) * i / (len(hs) - 1)
            link(ax, sw, (x, 0.93), c="#555555", lw=0.9, pb=port, tb=.27, fs=5.7)
            box(ax, x, 0.93, h, HOST, 0.62, 0.2, 6.2)
            ax.text(x, 0.68, t, ha="center", va="center", fontsize=5.7, linespacing=1.1)
    if s == "HQ":
        ax.text(3.15, 1.72, "ACC01 Gi2/0: AUTO01\n10.10.1.20 (V99)\nACC02 Gi2/0-3: DC\nmanagement (V99)", ha="center", va="center", fontsize=5.8,
                bbox=dict(fc="#fbf8ee", ec="none", pad=0.4), zorder=4)
    items = [(L3SW, "-", 1.2, "L3 routed"), (L2SW, "-", 2, "L2 trunk, forwarding"), (L2SW, "--", 1.4, "L2 trunk, ACC side blocked by STP"), ("#555555", "-", 0.9, "Access port")]
    for (c, ls, lw, t), x0 in zip(items, (0.15, 1.3, 2.95, 5.2)):
        ax.plot([x0, x0 + 0.28], [0.2, 0.2], color=c, ls=ls, lw=lw)
        ax.text(x0 + 0.33, 0.2, t, fontsize=6.3, va="center")
    save(fig, f"physical_{s.lower()}")


# ---------------------------------------------------------------- DC
def dc():
    fig, ax = canvas(6.3, 4.5)
    zone(ax, 0.05, 2.42, 6.2, 2.03, "Underlay: OSPF process 200, IPv4 /31 links", fs=7)
    zone(ax, 0.05, 1.0, 6.2, 1.36, "", "#e0f2f1", "#80b8b0")
    s1, s2, l1, l2 = (1.9, 3.85), (4.4, 3.85), (1.9, 2.72), (4.4, 2.72)
    net = lambda o: f"10.10.201.{o}/31"
    link(ax, s1, l1, c=L3SW, pa="Eth1", pb="Eth1", mid=net(0), ta=.27, tb=.27)
    link(ax, s1, l2, c=L3SW, pa="Eth2", pb="Eth1", ta=.24, tb=.24, mid=net(2), tm=.36)
    link(ax, s2, l1, c=L3SW, pa="Eth1", pb="Eth2", ta=.24, tb=.24, mid=net(4), tm=.66)
    link(ax, s2, l2, c=L3SW, pa="Eth2", pb="Eth2", mid=net(6), ta=.27, tb=.27)
    box(ax, *s1, "TVI-HQ-SPINE01  RR\nLo0 10.10.200.1", ROUTER, 1.5, 0.38)
    box(ax, *s2, "TVI-HQ-SPINE02  RR\nLo0 10.10.200.2", ROUTER, 1.5, 0.38)
    box(ax, *l1, "TVI-HQ-LEAF01\nLo0 .200.3  VTEP .200.33", L3SW, 1.6, 0.38, 6.6)
    box(ax, *l2, "TVI-HQ-LEAF02\nLo0 .200.4  VTEP .200.34", L3SW, 1.6, 0.38, 6.6)
    ax.plot([2.15, 4.15], [2.1, 2.1], color=ORANGE, lw=2.2, ls=(0, (4, 2)), zorder=3)
    ax.plot([2.15, 2.15], [2.1, 2.53], color=ORANGE, lw=2.2, ls=(0, (4, 2)), zorder=3)
    ax.plot([4.15, 4.15], [2.1, 2.53], color=ORANGE, lw=2.2, ls=(0, (4, 2)), zorder=3)
    lab(ax, 3.15, 2.1, "VXLAN, UDP 4789", 6.4, ORANGE, bold=True)
    ax.text(3.15, 1.62, "VRF TENANT1, L3VNI 50001\nVLAN 110 DC_APP  VNI 10110  10.10.204.0/24\nVLAN 120 DC_DB  VNI 10120  10.10.205.0/24\nanycast gateway .1 on both leaves", ha="center", va="center", fontsize=6.6, linespacing=1.3)
    link(ax, l1, (1.45, 1.22), c="#555555", pa="Eth4", ta=.3)
    link(ax, l2, (4.85, 1.22), c="#555555", pa="Eth4", ta=.3)
    box(ax, 1.2, 1.22, "DCHOST01\n10.10.204.11", HOST, 0.95, 0.32, 6.4)
    box(ax, 5.1, 1.22, "DCHOST02\n10.10.204.12", HOST, 0.95, 0.32, 6.4)
    d1, d2 = (0.62, 0.5), (5.68, 0.5)
    ax.plot([l1[0] - .8, 0.35, 0.35], [2.72, 2.72, 0.6], color=L3SW, lw=1.1, zorder=2)
    ax.plot([l2[0] + .8, 5.95, 5.95], [2.72, 2.72, 0.6], color=L3SW, lw=1.1, zorder=2)
    lab(ax, 0.72, 2.72, "Eth3", 6); lab(ax, 5.58, 2.72, "Eth3", 6)
    lab(ax, 0.37, 1.75, "10.10.201.\n16/30", 5.8, L3SW, bg="#e0f2f1"); lab(ax, 5.93, 1.75, "10.10.201.\n20/30", 5.8, L3SW, bg="#e0f2f1")
    box(ax, 0.75, 0.45, "DIST01  Gi1/3", L3SW, 1.15, 0.28)
    box(ax, 5.55, 0.45, "DIST02  Gi1/3", L3SW, 1.15, 0.28)
    ax.text(3.15, 0.45, "HQ campus boundary: OSPF area 1, NSSA no-summary\nDC receives a default route; campus receives 10.10.204.0/22", ha="center", va="center", fontsize=6.6, linespacing=1.3)
    save(fig, "dc_fabric")


# ---------------------------------------------------------------- service architecture
def services():
    fig, ax = canvas(6.3, 3.9)
    zone(ax, 0.05, 0.1, 1.75, 3.7, "Clients (each site)", fs=7)
    zone(ax, 2.25, 0.1, 1.45, 3.7, "Network path", "#f3f9f5", "#a7cbb8", fs=7, tc=L3SW)
    zone(ax, 4.15, 0.1, 2.1, 3.7, "Servers and services", "#fffaf0", "#d6c48b", fs=7, tc=L2SW)
    cl = [("Corporate PC\nVLAN 10, 20, 30", 3.2, "#dbe9f6"), ("IP phone\nVLAN 60", 2.6, "#e3f1e6"), ("Guest device\nVLAN 40", 2.0, "#fde7d6"), ("IoT device\nVLAN 50, 150-152", 1.4, "#f3e6f7"), ("AUTO01 / admin Mac\nVLAN 99", 0.55, "#e9ecef")]
    for t, y, c in cl:
        box(ax, 0.92, y, t, c, 1.5, 0.42, 6.6, "black", "#888888", 0.7, False)
    box(ax, 2.97, 3.05, "ACC01 / ACC02\nsnooping, DAI", L2SW, 1.25, 0.38, 6.4)
    box(ax, 2.97, 2.3, "DIST01 / DIST02\ngateway, relay, ACL", L3SW, 1.25, 0.38, 6.4)
    box(ax, 2.97, 1.55, "EDGE01 / EDGE02\nBGP, IPsec, NAT, QoS", ROUTER, 1.25, 0.38, 6.4)
    for a, b in ((2.86, 2.49), (2.11, 1.74)):
        ax.annotate("", xy=(2.97, b), xytext=(2.97, a), arrowprops=dict(arrowstyle="<|-|>", lw=1))
    for _, y, _ in cl[:4]:
        ax.plot([1.67, 2.35], [y, 3.05], color="#777777", lw=0.8, zorder=1)
    sv = [("SRV01 / SRV02  10.10.2.11, .12\nKea DHCP UDP 67, BIND UDP/TCP 53\nchrony UDP 123, rsyslog UDP 514", 3.15, "#fff3c4", 0.55),
          ("DC hosts  10.10.204.0/24\nHTTPS TCP 443 (policy)", 2.42, "#e0f2f1", 0.42),
          ("INET-SRV01  203.0.113.20\nHTTP TCP 80, Internet simulation", 1.72, "#fdf3f2", 0.42),
          ("12 campus switches\nSSH TCP 22 on VLAN 99", 0.55, "#e9ecef", 0.42)]
    for t, y, c, h in sv:
        box(ax, 5.2, y, t, c, 1.95, h, 6.4, "black", "#888888", 0.7, False)
    ax.annotate("", xy=(4.2, 3.15), xytext=(3.62, 2.42), arrowprops=dict(arrowstyle="<|-|>", lw=1, color=BLUE))
    ax.annotate("", xy=(4.2, 2.42), xytext=(3.62, 2.3), arrowprops=dict(arrowstyle="<|-|>", lw=1, color=BLUE))
    ax.annotate("", xy=(4.2, 1.72), xytext=(3.62, 1.55), arrowprops=dict(arrowstyle="<|-|>", lw=1, color=RED))
    ax.annotate("", xy=(4.2, 0.55), xytext=(1.67, 0.55), arrowprops=dict(arrowstyle="<|-|>", lw=1, color=GREY))
    lab(ax, 2.97, 0.55, "Netmiko over SSHv2", 6.4)
    ax.text(2.97, 1.13, "Branch requests cross\nthe IPsec tunnel to HQ", ha="center", va="center", fontsize=6.2, style="italic")
    save(fig, "service_architecture")


# ---------------------------------------------------------------- sequences
def lifelines(ax, names, xs, top, bot, w=0.95):
    for n, x in zip(names, xs):
        ax.plot([x, x], [bot, top], color="#999999", lw=0.8, ls=(0, (3, 2)), zorder=1)
        box(ax, x, top + 0.17, n, ROUTER, w, 0.36, 6.5)


def seq_client():
    fig, ax = canvas(6.3, 6.5)
    xs = [0.6, 1.85, 3.1, 4.35, 5.65]
    lifelines(ax, ["Hanoi PC10", "HN-DIST01\nrelay", "HN-EDGE01", "HQ-EDGE01", "HQ-SRV01\n10.10.2.11"], xs, 6.05, 0.1)
    P, D, E, H, S = xs
    y = 5.75
    def group(t, yt, yb, c):
        ax.add_patch(Rectangle((0.03, yb), 6.24, yt - yb, fc=c, ec="none", zorder=0))
        ax.text(0.07, yt - 0.09, t, fontsize=6.6, fontweight="bold", va="center", zorder=6, bbox=dict(fc=c, ec="none", pad=0.4))
    group("1. Address (DHCP)", 5.95, 4.3, "#f1f6fb")
    arrow(ax, P, D, 5.62, "DISCOVER (broadcast)")
    arrow(ax, D, E, 5.40, "unicast, giaddr 10.20.14.2")
    arrow(ax, E, H, 5.40, "ESP[GRE[DHCP]]", BLUE)
    arrow(ax, H, S, 5.40, "UDP 67")
    arrow(ax, S, H, 5.16, "OFFER 10.20.14.x")
    arrow(ax, H, E, 5.16, "ESP", BLUE)
    arrow(ax, E, D, 5.16, "UDP 67")
    arrow(ax, D, P, 5.16, "OFFER")
    arrow(ax, P, D, 4.92, "REQUEST")
    arrow(ax, D, S, 4.92, "relayed through the tunnel")
    arrow(ax, S, D, 4.68, "ACK: lease 3600 s, gateway .1, DNS .11 and .12")
    arrow(ax, D, P, 4.68, "ACK")
    ax.text(P + 0.02, 4.44, "ACC01 stores IP + MAC + port in the snooping table; DAI uses it", fontsize=6.2, style="italic", va="center", zorder=6, bbox=dict(fc="#f1f6fb", ec="none", pad=0.4))
    group("2. Name lookup (DNS)", 4.25, 3.4, "#f4faf5")
    arrow(ax, P, S, 3.88, "A? tvi-hq-srv01.lab.tvi.test   UDP 53, routed by DIST01, encrypted between the edges")
    arrow(ax, S, P, 3.6, "A 10.10.2.11")
    group("3. File transfer (HTTP over TCP)", 3.35, 1.0, "#fdf8ee")
    arrow(ax, P, S, 2.98, "SYN (MSS lowered to 1360 by the tunnel interface)")
    arrow(ax, S, P, 2.76, "SYN, ACK")
    arrow(ax, P, S, 2.54, "ACK, then GET /file HTTP/1.1")
    arrow(ax, S, H, 2.26, "segments 1..n")
    arrow(ax, H, E, 2.26, "ESP per segment", BLUE)
    arrow(ax, E, P, 2.26, "IPv4 packets up to 1400 bytes")
    arrow(ax, P, S, 2.02, "ACK (window opens)")
    arrow(ax, S, P, 1.74, "lost segment: retransmitted by TCP", ORANGE, "--")
    arrow(ax, S, P, 1.46, "last segment, FIN")
    arrow(ax, P, S, 1.2, "FIN, ACK")
    group("4. Failure during transfer", 0.95, 0.12, "#fdf3f2")
    ax.text(0.1, 0.45, "Tunnel A lost: BGP hold timer (15 s) expires, OSPF moves the route to EDGE02, tunnel B carries the retransmitted segments.\nAddresses do not change, so TCP can continue the same connection if the outage is shorter than its own timeout.",
            fontsize=6.3, va="center", linespacing=1.4, zorder=6, bbox=dict(fc="#fdf3f2", ec="none", pad=0.4))
    save(fig, "seq_client")


def seq_auto():
    fig, ax = canvas(6.3, 4.6)
    xs = [0.6, 2.45, 4.45, 5.7]
    lifelines(ax, ["Operator", "auto_provision.py", "Switch (SSH)", "backups/, logs/"], xs, 4.15, 0.1, 1.1)
    O, A, S, F = xs
    rows = [(O, A, "inventory, site, credentials via getpass"), (A, S, "SSHv2, host key check, privileged prompt"),
            (A, S, "show running-config / ip int brief / vlan brief"), (A, F, "before capture with UTC timestamp"),
            (A, O, "plan.txt with commands; PLAN_ONLY"), (O, A, "--apply --reviewed-run ID"),
            (A, S, "new capture, plan must equal reviewed plan"), (A, S, "send_config_set(commands)"),
            (A, F, "after capture"), (A, S, "plan again: must be empty, then write memory"),
            (A, F, "JSON event line: device, stage, status"), (A, O, "summary; exit 1 if any device failed")]
    for i, (a, b, t) in enumerate(rows):
        arrow(ax, a, b, 3.88 - i * 0.3, t, fs=6.4)
    ax.text(0.05, 0.17, "A timeout or authentication error is logged for that device and the loop goes on to the next one.", fontsize=6.3, style="italic",
            bbox=dict(fc="white", ec="none", pad=0.5), zorder=6)
    save(fig, "seq_automation")


def advanced():
    fig, ax = canvas(6.3, 4.3)
    zone(ax, 0.05, 2.75, 6.2, 1.5, "Zero trust access: who may reach which application", fs=7)
    st = [("Remote user\nmanaged laptop", 0.66), ("SASE PoP\npolicy, SWG", 1.9), ("Identity provider\nMFA", 3.15), ("App connector\noutbound TLS only", 4.4), ("Internal app\nERP, WMS, Git", 5.65)]
    for t, x in st:
        box(ax, x, 3.45, t, ROUTER if x not in (0.66, 5.65) else HOST, 1.02, 0.42, 6.4)
    ax.annotate("", xy=(1.36, 3.45), xytext=(1.16, 3.45), arrowprops=dict(arrowstyle="-|>", lw=1.2))
    ax.annotate("", xy=(2.61, 3.45), xytext=(2.44, 3.45), arrowprops=dict(arrowstyle="<|-|>", lw=1.2))
    ax.annotate("", xy=(5.11, 3.45), xytext=(4.94, 3.45), arrowprops=dict(arrowstyle="-|>", lw=1.2))
    ax.plot([1.9, 1.9, 4.4, 4.4], [3.24, 2.98, 2.98, 3.24], color=BLUE, lw=1.4, ls=(0, (4, 2)))
    lab(ax, 3.15, 2.98, "one TLS session per application, after the posture check", 6.3, BLUE)
    zone(ax, 0.05, 1.4, 6.2, 1.28, "SD-WAN: transport per application (each site has two edges)", "#f3f9f5", "#a7cbb8", fs=7, tc=L3SW)
    for i, (t, c) in enumerate((("MPLS L3VPN: voice, video, ERP", L3SW), ("Internet A + B, IPsec: bulk R&D data, backup path for all", BLUE), ("Internet, local breakout through SASE: SaaS, Guest", ORANGE))):
        y = 2.27 - i * 0.29
        ax.plot([0.95, 5.35], [y, y], color=c, lw=2.2)
        lab(ax, 3.15, y, t, 6.4, c, bg="#f3f9f5", bold=True)
    box(ax, 0.55, 1.98, "Branch\nedges", ROUTER, 0.75, 0.62, 6.5)
    box(ax, 5.75, 1.98, "HQ edges,\nDC, SaaS", ROUTER, 0.75, 0.62, 6.5)
    zone(ax, 0.05, 0.05, 6.2, 1.28, "Wireless: CAPWAP control to HQ, user traffic switched locally", "#fbf8ee", "#d6c48b", fs=7, tc=L2SW)
    for t, x, c in (("Client\n802.1X EAP-TLS", 0.66, HOST), ("AP, FlexConnect\nmgmt VLAN 98", 2.15, L2SW), ("WLC pair at HQ\nactive / standby", 4.0, ROUTER), ("RADIUS\nreturns VLAN", 5.65, HOST)):
        box(ax, x, 0.72, t, c, 1.04, 0.42, 6.4)
    ax.annotate("", xy=(1.6, 0.72), xytext=(1.17, 0.72), arrowprops=dict(arrowstyle="<|-|>", lw=1.1))
    ax.annotate("", xy=(3.45, 0.72), xytext=(2.7, 0.72), arrowprops=dict(arrowstyle="<|-|>", lw=1.1, color=BLUE))
    lab(ax, 3.07, 0.88, "UDP 5246", 6, BLUE, bg=None)
    ax.annotate("", xy=(5.1, 0.72), xytext=(4.55, 0.72), arrowprops=dict(arrowstyle="<|-|>", lw=1.1))
    lab(ax, 4.83, 0.88, "UDP 1812", 6, bg=None)
    ax.text(2.15, 0.27, "VLAN 10, 20, 30, 40 or 50 on the local trunk", ha="center", fontsize=6.3, va="center")
    save(fig, "advanced_design")


if __name__ == "__main__":
    logical()
    for name in ("HQ", "HN", "DN"):
        site(name)
    dc()
    services()
    seq_client()
    seq_auto()
    advanced()
