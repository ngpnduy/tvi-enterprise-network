#!/usr/bin/env python3
"""Generate the editable WAN, campus and fabric overview with port schedules."""
import csv
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree

ROOT = Path(__file__).resolve().parents[1]
with (ROOT / "addressing/link-map.csv").open(encoding="utf-8") as stream:
    links = [r for r in csv.DictReader(stream) if "OOB" not in r["link_type"]]

book = Element("mxfile", host="gen_diagram.py")
page = SubElement(book, "diagram", name="Logical topology v1")
model = SubElement(page, "mxGraphModel", pageWidth="2200", pageHeight="2120", grid="0")
root = SubElement(model, "root")
SubElement(root, "mxCell", id="0")
SubElement(root, "mxCell", id="1", parent="0")
navy, teal, slate = "#144269", "#087B79", "#53657C"
sites = {"HN": 320, "HQ": 1100, "DN": 1880}
positions = {}
ids = {}


def box(label, x, y, w, h, fill, size=15, bold=False, color="#FFFFFF", left=False, uid=None):
    align = "align=left;spacingLeft=10;" if left else "align=center;"
    style = (f"strokeColor=none;fillColor={fill};fontColor={color};fontSize={size};"
             f"fontStyle={int(bold)};fontFamily=Helvetica;{align}")
    if uid:
        style += "rounded=1;arcSize=18;"
    cell = SubElement(root, "mxCell", id=uid or f"text{len(root)}", parent="1",
                      vertex="1", value=label, style=style)
    SubElement(cell, "mxGeometry", x=str(x), y=str(y), width=str(w), height=str(h),
               **{"as": "geometry"})


def device(name, x, y, fill, width=156):
    uid = f"n{len(ids)+2}"
    positions[name] = (x, y)
    ids[name] = uid
    small = width < 130
    box(name.removeprefix("TVI-"), x-width//2, y-24, width, 48, fill,
        12 if small else 16, True, uid=uid)


box("TVI   /   Logical topology", 24, 16, 740, 50, "none", 32, True, navy, True)
box("Dual-stack WAN   /   Three campuses   /   HQ data center", 24, 70, 740, 32,
    "none", 17, False, slate, True)
for i, (label, color) in enumerate([("ISP A", "#236DAC"), ("ISP B", "#7556A6"),
                                   ("IPsec  ·  dashed", "#B55C0E"), ("LACP Po1", teal),
                                   ("Layer 2", "#B38933"), ("Routed", slate)]):
    box(label, 1150+170*i, 34, 158, 38, color, 15, True)

device("TVI-ISPA-R01", 860, 202, "#236DAC")
device("TVI-ISPB-R01", 1340, 202, "#7556A6")
device("TVI-INET-SRV01", 534, 202, slate)
for site, center in sites.items():
    dx = 230 if site == "HQ" else 145
    for role, y, fill in [("EDGE", 454, navy), ("DIST", 600, teal), ("ACC", 746, navy)]:
        for i in (1, 2):
            device(f"TVI-{site}-{role}0{i}", center + (2*i-3)*dx, y, fill)
for role, y in [("SPINE", 1050), ("LEAF", 1185)]:
    for i in (1, 2):
        device(f"TVI-HQ-{role}0{i}", 870+(i-1)*460, y, "#654A90")

children = {}
for row in links:
    if row["link_type"].startswith("Access port"):
        children.setdefault(row["device_a"], []).append(row["device_b"])
for parent, hosts in children.items():
    x, y = positions[parent]
    for i, host in enumerate(hosts):
        if "LEAF" in parent:
            device(host, x, 1310, slate)
        else:
            step = 86 if len(hosts) > 3 else 90
            device(host, x + (2*i-len(hosts)+1)*step//2, 872, slate, step-6)

titles = [("Hanoi", "HN", 20, 600, 20), ("Ho Chi Minh City", "HQ", 650, 900, 10),
          ("Da Nang", "DN", 1580, 600, 30)]
for city, site, x, width, subnet in titles:
    box(f"{city}   /   AS650{subnet}    ·    10.{subnet}.0.0/16    ·    2001:db8:{subnet}::/48",
        x, 116, width, 42, "#E6F0F7", 17, True, navy)
box("HQ data center   /   EVPN–VXLAN   ·   AS65040", 680, 938, 840, 44,
    "#EFEAF7", 18, True, "#654A90")

# Separate provider and encrypted paths above the campus routers.
groups = {s: [] for s in (*sites, "WAN", "DC")}
for eid, row in enumerate(links, start=len(ids)+2):
    a, b = row["device_a"], row["device_b"]
    key, kind = row["link_id"], row["link_type"]
    ax, ay = positions[a]
    bx, by = positions[b]
    group = key.split("-")[0]
    color, weight, extra, points = slate, 2, "", []
    label = f"{row['port_a']}–{row['port_b']}"
    if row["ipv4_subnet"]:
        label += " " + row["ipv4_subnet"]
    if kind.startswith("Access port"):
        label = f"{row['port_a']} v{row['allowed_vlans']}"
    if kind.startswith("Overlay"):
        group = "WAN"
        label = f"{key} {row['ipv4_subnet']}"
        color, weight, extra = "#B55C0E", 3, "dashed=1;dashPattern=5 4;"
        lane = 357 if key.endswith("A") else 397
        direction = -1 if "HN" in b else 1
        points = [(ax+direction*48, lane), (bx-direction*48, lane)]
    elif "-WAN-" in key:
        group = "WAN"
        first = key.endswith("A")
        color = "#236DAC" if first else "#7556A6"
        idx = {"HN": -1, "HQ": 0, "DN": 1}[key[:2]]
        lane = (260 if first else 310) + idx*14
        points = [(ax+idx*54, lane), (bx, lane)] if idx else []
    elif group == "ISP":
        group = "WAN"
    elif key.startswith("DC-BND"):
        side = 632 if key.endswith("01") else 1568
        points = [(side, ay), (side, by)]
    elif kind.startswith("L2"):
        color = "#B38933"
    if "LACP" in kind:
        color, weight = teal, 3
        offset = 0.23 if row["port_a"] == "Gi0/0" else 0.77
        extra = f"exitX=1;entryX=0;exitY={offset};entryY={offset};"
    groups[group].append(row)
    # Keep the original edge values editable. The schedule displays their details.
    style = (f"endArrow=none;strokeWidth={weight};strokeColor={color};noLabel=1;"
             f"rounded=1;edgeStyle=none;{extra}")
    edge = SubElement(root, "mxCell", id=f"e{eid}", value=label,
                      source=ids[a], target=ids[b], style=style, edge="1", parent="1")
    geo = SubElement(edge, "mxGeometry", relative="1", **{"as": "geometry"})
    if points:
        route = SubElement(geo, "Array", **{"as": "points"})
        for x, y in points:
            SubElement(route, "mxPoint", x=str(x), y=str(y))


def schedule(group, title, x, y, width):
    box(title, x, y, width, 40, navy, 17, True, left=True)
    widths = [int(width*p) for p in (0.21, 0.26, 0.27)]
    widths.append(width-sum(widths))
    rows = [("Link", "Endpoint A", "Endpoint B", "IPv4 / VLAN")]
    for r in groups[group]:
        def endpoint(side):
            name = r["device_"+side].removeprefix("TVI-").removeprefix(group+"-")
            port = r["port_"+side].replace("Ethernet", "Et")
            return f"{name}  {port}"
        detail = r["ipv4_subnet"] or ("VLAN " + r["allowed_vlans"] if
                 r["link_type"].startswith("Access port") else "Trunk")
        rows.append((r["link_id"], endpoint("a"), endpoint("b"), detail))
    for i, values in enumerate(rows):
        left = x
        for value, w in zip(values, widths):
            fill = "#DCEAF4" if not i else ("#F6F9FC" if i % 2 else "#EAF2F7")
            box(value, left, y+40+i*27, w, 27, fill, 13, not i, navy, True)
            left += w


schedule("WAN", "WAN   /   Provider links and IPsec tunnels", 20, 938, 600)
schedule("DC", "Data center   /   Fabric and boundary links", 1580, 938, 600)
box("For out-of-band management links, see the physical DC diagram.", 1580, 1236,
    600, 40, "none", 14, False, slate, True)
for i, (city, site, *_) in enumerate(titles):
    schedule(site, city + "   /   Campus links", 20+726*i, 1370, 708)

ElementTree(book).write(ROOT / "diagrams/logical-topology.drawio", encoding="utf-8",
                        xml_declaration=True)
