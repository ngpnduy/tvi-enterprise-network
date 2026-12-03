#!/usr/bin/env python3
"""Sinh design/diagrams/logical-topology.drawio từ design/link-map.csv (owner: Người 1).

Chạy sau gen_design.py:  python3 design/tools/gen_diagram.py
Mở bằng draw.io / diagrams.net, chỉnh vị trí nếu cần rồi export PNG cho report.
"""
import csv
import html
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
links = list(csv.DictReader(open(ROOT / "link-map.csv", encoding="utf-8")))

STYLE = {
    "ISP": "shape=cloud;whiteSpace=wrap;fillColor=#f5f5f5;strokeColor=#666666;",
    "EDGE": "rounded=1;whiteSpace=wrap;fillColor=#dae8fc;strokeColor=#6c8ebf;",
    "DIST": "rounded=1;whiteSpace=wrap;fillColor=#d5e8d4;strokeColor=#82b366;",
    "ACC": "rounded=1;whiteSpace=wrap;fillColor=#fff2cc;strokeColor=#d6b656;",
    "SPINE": "rounded=1;whiteSpace=wrap;fillColor=#e1d5e7;strokeColor=#9673a6;",
    "LEAF": "rounded=1;whiteSpace=wrap;fillColor=#e1d5e7;strokeColor=#9673a6;",
    "HOST": "rounded=0;whiteSpace=wrap;fillColor=#ffffff;strokeColor=#999999;fontSize=9;",
}
EDGE_STYLE = {
    "Overlay": "endArrow=none;dashed=1;strokeColor=#d79b00;strokeWidth=2;fontSize=8;",
    "LACP": "endArrow=none;strokeWidth=3;strokeColor=#82b366;fontSize=8;",
    "L2": "endArrow=none;strokeColor=#d6b656;fontSize=8;",
    "eBGP": "endArrow=none;strokeColor=#6c8ebf;strokeWidth=2;fontSize=8;",
    "default": "endArrow=none;strokeColor=#333333;fontSize=8;",
}

COLS = {"HN": 0, "HQ": 520, "DC": 1040, "DN": 1400}
pos = {}


def place(name, x, y, w=150, hgt=44):
    pos[name] = (x, y, w, hgt)


place("TVI-ISPA-R01", 560, 20, 170, 80)
place("TVI-ISPB-R01", 980, 20, 170, 80)
place("TVI-INET-SRV01", 790, 0, 120, 40)
for site in ("HN", "HQ", "DN"):
    x = COLS[site]
    place(f"TVI-{site}-EDGE01", x + 20, 200)
    place(f"TVI-{site}-EDGE02", x + 240, 200)
    place(f"TVI-{site}-DIST01", x + 20, 340)
    place(f"TVI-{site}-DIST02", x + 240, 340)
    place(f"TVI-{site}-ACC01", x + 20, 480)
    place(f"TVI-{site}-ACC02", x + 240, 480)
x = COLS["DC"]
place("TVI-HQ-SPINE01", x, 340)
place("TVI-HQ-SPINE02", x + 180, 340)
place("TVI-HQ-LEAF01", x, 480)
place("TVI-HQ-LEAF02", x + 180, 480)

# endpoints: xếp dưới switch cha
children = {}
for lk in links:
    if lk["link_type"].startswith("Access port") and lk["device_b"] not in pos:
        children.setdefault(lk["device_a"], []).append((lk["device_b"], lk["allowed_vlans"]))
for parent, kids in children.items():
    px, py, _, _ = pos[parent]
    for i, (k, v) in enumerate(kids):
        place(k, px - 30 + (i % 3) * 72, py + 110 + (i // 3) * 56, 68, 44)

cells, eid = [], 2
ids = {}
for name, (x, y, w, hgt) in pos.items():
    role = next((r for r in ("ISP", "EDGE", "DIST", "ACC", "SPINE", "LEAF") if r in name), "HOST")
    label = name.replace("TVI-", "")
    ids[name] = f"n{eid}"
    cells.append(f'<mxCell id="n{eid}" value="{html.escape(label)}" style="{STYLE[role]}" vertex="1" parent="1">'
                 f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{hgt}" as="geometry"/></mxCell>')
    eid += 1

for lk in links:
    if "OOB" in lk["link_type"]:
        continue  # mgmt OOB tới HQ-ACC02 không vẽ để đỡ rối; xem link-map
    a, b = lk["device_a"], lk["device_b"]
    t = lk["link_type"]
    key = ("Overlay" if t.startswith("Overlay") else "LACP" if "LACP" in t else
           "eBGP" if "eBGP" in t else "L2" if t.startswith("L2") else "default")
    if t.startswith("Access port"):
        label = f"{lk['port_a']} v{lk['allowed_vlans']}"
    elif key == "Overlay":
        label = f"{lk['link_id']} {lk['ipv4_subnet']}"
    else:
        label = f"{lk['port_a']}–{lk['port_b']}" + (f" {lk['ipv4_subnet']}" if lk["ipv4_subnet"] else "")
    pts = ""
    if key == "Overlay":  # kéo tunnel lên phía trên hàng EDGE cho khỏi đè box
        lane = 175 - 8 * sum(1 for c in cells if "dashed=1" in c)
        (ax_, ay, aw, _), (bx, by, bw, _) = pos[a], pos[b]
        pts = (f'<Array as="points"><mxPoint x="{ax_ + aw / 2}" y="{lane}"/>'
               f'<mxPoint x="{bx + bw / 2}" y="{lane}"/></Array>')
    cells.append(f'<mxCell id="e{eid}" value="{html.escape(label)}" style="{EDGE_STYLE[key]}" edge="1" parent="1" '
                 f'source="{ids[a]}" target="{ids[b]}"><mxGeometry relative="1" as="geometry">{pts}</mxGeometry></mxCell>')
    eid += 1

titles = [("HANOI 10.20.0.0/16 · 2001:db8:20::/48 · AS65020", COLS["HN"]),
          ("HQ 10.10.0.0/16 · 2001:db8:10::/48 · AS65010", COLS["HQ"]),
          ("HQ DATA CENTER EVPN-VXLAN · AS65040", COLS["DC"]),
          ("DA NANG 10.30.0.0/16 · 2001:db8:30::/48 · AS65030", COLS["DN"])]
for t, x in titles:
    cells.append(f'<mxCell id="t{eid}" value="{html.escape(t)}" style="text;fontStyle=1;fontSize=12;align=left;" '
                 f'vertex="1" parent="1"><mxGeometry x="{x}" y="120" width="420" height="24" as="geometry"/></mxCell>')
    eid += 1
note = ("design-v1 DRAFT – sinh tự động từ link-map.csv. Nét đứt cam: IPsec overlay (logical). "
        "Nét xanh lá đậm: LACP Po1. EDGE01→ISP-A, EDGE02→ISP-B. OOB mgmt DC→HQ-ACC02 VLAN 99 không vẽ.")
cells.append(f'<mxCell id="t{eid}" value="{html.escape(note)}" style="text;fontSize=10;align=left;whiteSpace=wrap;" '
             f'vertex="1" parent="1"><mxGeometry x="0" y="20" width="520" height="60" as="geometry"/></mxCell>')

xml = ('<mxfile host="gen_diagram.py"><diagram name="Logical topology v1"><mxGraphModel dx="1800" dy="900" grid="1" '
       'gridSize="10" page="1" pageWidth="1900" pageHeight="1000"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
       + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")
out = ROOT / "diagrams" / "logical-topology.drawio"
out.parent.mkdir(exist_ok=True)
out.write_text(xml, encoding="utf-8")
print(f"OK: {out} ({len(pos)} node)")
