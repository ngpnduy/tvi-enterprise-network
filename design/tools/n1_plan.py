#!/usr/bin/env python3
"""Người 1: kiểm tra IP plan với nhu cầu thật và sinh hai tài liệu thiết kế.

    python3 design/tools/n1_plan.py          # kiểm tra + ghi design/capacity-2030.md, design/backbone-availability.md
    python3 design/tools/n1_plan.py --check  # chỉ kiểm tra (exit 1 nếu lỗi hoặc file lệch)

Không đổi subnet đang chạy trong lab. Mở rộng 2030 lấy từ khối dự trữ 10.S.128.0/17 (D08).
"""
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
INFRA = 10                 # .1–.10 mỗi subnet: VIP, hai DIST, static (D10)

# Nhu cầu theo đề: 4.000+ người dùng hiện tại, 10.000+ IoT, 10.000+ người dùng năm 2030.
# Đề chỉ cho tổng; chia theo site là GIẢ ĐỊNH theo vai trò site (HQ điều hành, HN R&D, DN kho vận).
USERS_2026 = {"HQ": 1700, "HN": 1100, "DN": 1200}
USERS_2030 = {"HQ": 4250, "HN": 2750, "DN": 3000}
IOT_2026 = {"HQ": 2000, "HN": 4000, "DN": 4000}
IOT_2030 = {"HQ": 4000, "HN": 8000, "DN": 8000}          # giả định gấp đôi
PHONE_PER_USER, GUEST_PER_USER = 1.0, 0.25
GROWTH = 0.30              # chính sách dự phòng của D10

# Mở rộng 2030 trong 10.S.128.0/17. Thứ tự = thứ tự cấp phát.
EXPANSION = [
    (11, "EXEC_FINANCE_2", 21, "CORP"), (21, "RND_ENGINEERING_2", 21, "CORP"),
    (31, "LOGISTICS_OPS_2", 21, "CORP"), (61, "VOICE_2", 20, "VOICE"),
    (41, "GUEST_2", 21, "GUEST"), (98, "AP_MGMT", 24, "AP"),
]

# Độ sẵn sàng: giả định thiết bị doanh nghiệp, có dự phòng thiết bị tại chỗ.
MTBF = {"switch": 200_000, "router": 150_000, "link": 500_000}     # giờ
MTTR = {"switch": 4, "router": 4, "link": 8}                        # giờ
ISP_SLA = 0.999                                                     # cam kết thường gặp của một đường Internet
HOURS = 8760


def plan():
    rows = list(csv.DictReader((ROOT / "design/ip-plan.csv").open(encoding="utf-8")))
    vlan = {}
    for r in rows:
        if r["site"] in SITES and r["vlan_id"].isdigit() and r["device"].endswith("DIST01"):
            vlan[(r["site"], int(r["vlan_id"]))] = r
    return rows, vlan


def usable(net):
    return ip.ip_network(net).num_addresses - 2 - INFRA


def checks(rows, vlan):
    """T01: không chồng lấn, nằm đúng /16 của site, khớp startup-config đã export."""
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
                    errs.append(f"Chồng lấn {a} ({ka}) và {b} ({kb})")
    for (s, v), r in vlan.items():
        if not ip.ip_network(r["ipv4_subnet"]).subnet_of(ip.ip_network(f"10.{SITES[s]}.0.0/16")):
            errs.append(f"{s} VLAN {v} nằm ngoài /16 của site")
    seen = 0
    for s, folder in FOLDER.items():
        for d in ("DIST01", "DIST02"):
            p = ROOT / f"configurations/{folder}/TVI-{s}-{d}_startup.cfg"
            if not p.exists():
                errs.append(f"Thiếu {p.name}")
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
    """Số kiểu Việt Nam: 4.000."""
    return f"{n:,}".replace(",", ".")


def need(n):
    return math.ceil(n * (1 + GROWTH))


def capacity_md(vlan, exp, t01, seen):
    zone_cap = lambda s, ids: sum(usable(vlan[(s, v)]["ipv4_subnet"]) for v in ids if (s, v) in vlan)
    exp_cap = lambda s, z: sum(n.num_addresses - 2 - INFRA for (a, v), x in exp.items() if a == s and v != "free"
                               for name, n, zone in [x] if zone == z)
    L = ["# Phương án địa chỉ cho 4.000+ người dùng, 10.000+ IoT và 10.000+ người dùng năm 2030 — Người 1", "",
         "Sinh bởi `design/tools/n1_plan.py` từ `design/ip-plan.csv`. Không sửa tay.", "",
         "**Nguyên tắc:** giữ nguyên mọi subnet đang chạy trong lab (đã có cấu hình switch, DHCP, ACL). Phần tăng thêm đến 2030 lấy từ khối dự trữ `10.S.128.0/17` của từng site (D08). Nhờ vậy aggregate /16 và /48 quảng bá qua WAN không đổi, BGP và prefix-list của Người 3 không phải sửa.", "",
         "**Giả định:** đề chỉ cho tổng số. Chia theo site như bảng dưới theo vai trò site; mỗi người dùng một điện thoại IP; khách bằng 25% người dùng; IoT 2030 gấp đôi. Dự phòng 30% (D10) áp lên nhu cầu; .1–.10 mỗi subnet dành cho hạ tầng.", "",
         "## 1. Nhu cầu và sức chứa hiện tại (2026)", "",
         "| Site | Người dùng | Cần (+30%) | Sức chứa VLAN 10/20/30 | Điện thoại cần | Sức chứa VLAN 60 | Khách cần | Sức chứa VLAN 40 | IoT | Sức chứa IoT |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    tot, short = [0] * 9, []
    for s in SITES:
        u, i_ = USERS_2026[s], IOT_2026[s]
        vals = [u, need(u), zone_cap(s, CORP), need(u * PHONE_PER_USER), zone_cap(s, VOICE),
                need(u * GUEST_PER_USER), zone_cap(s, GUEST), i_, zone_cap(s, IOT)]
        tot = [a + b for a, b in zip(tot, vals)]
        L.append(f"| {s} | " + " | ".join(f(x) for x in vals) + " |")
        for label, raw, cap in (("người dùng", u, vals[2]), ("điện thoại", u * PHONE_PER_USER, vals[4]),
                                ("khách", u * GUEST_PER_USER, vals[6]), ("IoT", i_, vals[8])):
            if cap < raw:
                short.append(f"{s}: {label} cần {f(math.ceil(raw))}, subnet hiện có {f(cap)} — **thiếu ngay**")
            elif cap < need(raw):
                short.append(f"{s}: {label} đủ hiện tại ({f(math.ceil(raw))}/{f(cap)}) nhưng chưa đủ dự phòng 30%")
    L.append("| **Tổng** | " + " | ".join(f"**{f(x)}**" for x in tot) + " |")
    L += ["", f"Tổng: {f(tot[0])} người dùng trên {f(tot[2])} địa chỉ; {f(tot[7])} IoT trên {f(tot[8])} địa chỉ của "
          f"{sum(1 for (s, v) in vlan if v in IOT)} zone /21, mỗi zone tối đa 1.000 thiết bị (D09). Chỗ chưa đạt:", ""]
    L += [f"- {x}" for x in short] or ["- Không có."]
    L += ["", "Cách xử lý: bật VLAN mở rộng ở mục 2 cho đúng nhóm đó (thoại thiếu ngay thì bật VLAN 61 trước khi triển khai đủ điện thoại). Không nới subnet đang chạy.", "",
          "## 2. Mở rộng đến 2030 (10.000+ người dùng)", "",
          "Mỗi site thêm cùng một bộ VLAN, cấp từ `10.S.128.0/17`. IPv6 theo quy tắc sẵn có `2001:db8:S:<VLAN>::/64`. VLAN 98 `AP_MGMT` là VLAN quản trị AP còn thiếu trong thiết kế wireless (`docs/advanced-design.md`).", "",
          "| VLAN | Tên | HQ | Hanoi | Da Nang | Địa chỉ dùng được mỗi site |", "|---:|---|---|---|---|---:|"]
    for vid, name, plen, _ in EXPANSION:
        L.append(f"| {vid} | {name} | " + " | ".join(str(exp[(s, vid)][1]) for s in SITES)
                 + f" | {f(2 ** (32 - plen) - 2 - INFRA)} |")
    L += ["", "| Site | Người dùng 2030 | Cần (+30%) | Sức chứa 2026 + mở rộng | Điện thoại cần | Sức chứa thoại | IoT 2030 | Sức chứa IoT (/18) | Còn trống trong /17 |",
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
    L += ["", f"Kết luận: {'đủ' if ok else 'CHƯA ĐỦ'} cho nhu cầu 2030 kể cả dự phòng 30%, chưa dùng tới các khối còn trống ở cột cuối.", "",
          "**Khi bật một VLAN mở rộng:** Người 1 thêm vào `gen_design.py`; Người 2 thêm VLAN, trunk và FHRP; Người 4 chạy lại `gen_n4.py` để ACL, DHCP scope và QoS nhận subnet mới (zone CORP/VOICE/GUEST trong `gen_n4.py` đang liệt kê theo VLAN ID). Site mới sau 2030 dùng `10.40.0.0/16` trở đi, cùng quy tắc.", "",
          "## 3. Kiểm tra T01", "",
          f"- Không có subnet chồng lấn trong `ip-plan.csv`; mọi VLAN nằm trong /16 của site.",
          f"- {seen} địa chỉ SVI trên 6 DIST trong `configurations/*/TVI-*-DIST0*_startup.cfg` (export từ thiết bị ngày 16/12) khớp `ip-plan.csv`."
          if not t01 else "- LỖI:\n" + "\n".join(f"  - {e}" for e in t01), ""]
    return "\n".join(L), ok


def avail(name):
    return MTBF[name] / (MTBF[name] + MTTR[name])


def par(a, n=2):
    return 1 - (1 - a) ** n


def downtime(a):
    m = (1 - a) * HOURS * 60
    if m >= 1:
        return f"{m:.1f} phút/năm".replace(".", ",")
    return f"{m * 60:.2g} giây/năm".replace(".", ",") if m * 60 >= 0.01 else "< 0,01 giây/năm"


def availability_md():
    sw, rt, ln = avail("switch"), avail("router"), avail("link")
    pct = lambda a: "> 99,99999%" if a > 0.9999999 else f"{a * 100:.6f}%".replace(".", ",")
    core = par(sw) * par(ln)                                   # cặp DIST + Po1 hai dây
    uplink = par(ln)                                           # ACC có hai uplink tới hai DIST
    wan = par(rt * ISP_SLA * ln)                               # hai nhánh EDGE+ISP độc lập
    site = core * uplink * par(ln) * wan                       # DIST↔EDGE hai đường
    endpoint = sw * ln * site                                  # thêm ACC và dây máy trạm (một NIC)
    dc = par(sw) * par(sw)                                     # 2 spine, leaf của máy chủ có hai đường
    rows = [("Một switch", sw), ("Một router", rt), ("Một dây/quang", ln), ("Một đường ISP (SLA)", ISP_SLA),
            ("Lõi campus: 2 DIST + Po1", core), ("Đi Internet: 2×(EDGE + ISP)", wan),
            ("Từ uplink của ACC ra Internet", site), ("Máy trạm một NIC (thêm ACC + dây)", endpoint),
            ("Fabric DC: 2 spine, máy chủ dual-home 2 leaf", dc)]
    L = ["# Backbone 10/40 Gbps và mục tiêu sẵn sàng 99,99% — Người 1", "",
         "Phần số liệu sinh bởi `design/tools/n1_plan.py`. **Đây là thiết kế cho mạng thật.** Liên kết GNS3 không có tốc độ và IOSv chỉ chuyển tiếp vài trăm Mbps, nên lab không đo được 10/40 Gbps hay 99,99%; lab chỉ kiểm chứng cơ chế dự phòng và thời gian chuyển mạch (T02, T03, T07, T11).", "",
         "## 1. Băng thông theo lớp", "",
         "| Đoạn | Thiết bị thật | Liên kết | Tỉ lệ oversubscription | Lab |",
         "|---|---|---|---|---|",
         "| Máy trạm → ACC | 48 × 1 Gbps PoE+ | 1 Gbps; AP Wi-Fi 6 dùng mGig 2,5 Gbps | — | Gi1/x |",
         "| ACC → DIST | 2 × 10 Gbps, mỗi DIST một dây (không ghép chéo) | 10 Gbps | 48 : 20 = 2,4 : 1 (chỉ một uplink forwarding do STP: 4,8 : 1) | Gi0/0, Gi0/1 |",
         "| DIST01 ↔ DIST02 (Po1) | 2 × 40 Gbps LACP | 80 Gbps | Gánh được toàn bộ uplink của một DIST khi DIST kia mất đường | Po1 = Gi0/0–0/1 |",
         "| DIST ↔ EDGE | 10 Gbps, mỗi DIST nối cả hai EDGE | 10 Gbps | WAN nhỏ hơn nhiều 10 Gbps | Gi1/1, Gi1/2 |",
         "| DIST ↔ leaf biên DC | 40 Gbps mỗi cặp | 40 Gbps | Lưu lượng người dùng → ứng dụng DC | Gi1/3 |",
         "| Leaf ↔ spine | 2 × 40 Gbps tới mỗi spine (4 uplink/leaf, ECMP) | 160 Gbps/leaf | 48 × 10 Gbps : 160 = 3 : 1 | 1 dây/spine |",
         "| Máy chủ → leaf | 2 × 10/25 Gbps tới hai leaf | 10/25 Gbps | — | 1 VPCS/leaf |", "",
         "Mọi router và switch L3 đặt `auto-cost reference-bandwidth 100000` (100 Gbps) để OSPF phân biệt được 10/40/100 Gbps; mặc định 100 Mbps làm mọi cổng ≥ 100 Mbps có cùng cost 1. Trong lab mọi cổng đều là Gigabit nên không đổi cost hiện tại.", "",
         "## 2. Tính độ sẵn sàng", "",
         f"Công thức: một phần tử A = MTBF / (MTBF + MTTR); hai phần tử song song 1 − (1 − A)²; nối tiếp nhân với nhau. Giả định: switch MTBF {f(MTBF['switch'])} giờ, router {f(MTBF['router'])} giờ, dây {f(MTBF['link'])} giờ; MTTR {MTTR['switch']} giờ (có thiết bị dự phòng tại chỗ), dây {MTTR['link']} giờ; mỗi ISP {ISP_SLA * 100:.1f}%.".replace("99.9%", "99,9%"), "",
         "| Thành phần | Độ sẵn sàng | Thời gian gián đoạn |", "|---|---:|---:|"]
    L += [f"| {n} | {pct(a)} | {downtime(a)} |" for n, a in rows]
    budget = 0.0001 * HOURS * 60
    margin = (1 - endpoint) * HOURS * 60
    L += ["", "99,99% cho phép " + f"{budget:.1f}".replace(".", ",") + " phút gián đoạn mỗi năm.", "",
          "- Lõi campus, đường ra Internet và fabric DC vượt xa mục tiêu vì phần tử nào cũng có cặp. Riêng hai ISP 99,9% chỉ cho kết quả này khi hai nhà mạng thật sự độc lập (khác tuyến cáp, khác điểm vào tòa nhà); dùng chung một tuyến thì đường Internet chỉ còn 99,9%.",
          f"- Máy trạm một NIC đạt {pct(endpoint)} ({margin:.1f} phút/năm) trên lý thuyết, nhưng dùng gần {margin / budget:.0%} ngân sách: switch access và dây tới máy là điểm lỗi đơn, mỗi lần hỏng mất trọn MTTR {MTTR['switch']} giờ cho các máy trên switch đó. Máy chủ và thiết bị quan trọng phải cắm hai NIC tới hai switch.".replace(".", ",", 1),
          "- Bảng chỉ tính phần cứng. Mỗi sự cố còn gây gián đoạn trong lúc hội tụ, và lỗi cấu hình thường chiếm phần lớn thời gian dừng thật.", "",
          "## 3. Thời gian hội tụ đã đo trong lab", "",
          "| Sự cố | Cơ chế | Kết quả lab | Nguồn |", "|---|---|---|---|",
          "| Mất DIST01 (gateway IPv4) | HSRPv2 | Mất 2 gói khi chuyển, 2 gói khi lấy lại | T03, `tests/evidence/lan/T03_FHRP_2026-12-15.md` |",
          "| Mất một dây Po1 | LACP | Mất 2–21 gói; lâu nhất khoảng 16 giây khi cắm lại | T02, `tests/evidence/lan/T02_LACP_2026-12-14.md` |",
          "| Gateway IPv6 | VRRPv3 | Không đạt trên IOSvL2 (giới hạn image) | T03, D11 |",
          "| Mất một spine | OSPF underlay, hello 1 s / dead 3 s | Chờ đo | `tests/procedures/N1_dc_underlay_tests.md` |", "",
          "Muốn đạt 99,99% trên mạng thật cần thêm: BFD trên mọi liên kết định tuyến (phát hiện lỗi dưới 1 giây); hai nguồn điện và UPS cho DIST, EDGE, spine; thiết bị dự phòng để MTTR ≤ 4 giờ; giám sát Syslog/NTP đã có ở HQ; và thay đổi cấu hình theo quy trình canary của Người 5.", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    rows, vlan = plan()
    t01, seen = checks(rows, vlan)
    exp, e2 = expansion(vlan)
    cap, ok = capacity_md(vlan, exp, t01 + e2, seen)
    files = {"design/capacity-2030.md": cap, "design/backbone-availability.md": availability_md()}
    stale = [p for p, t in files.items() if not (ROOT / p).exists() or (ROOT / p).read_text(encoding="utf-8") != t]
    if not a.check:
        for p in stale:
            (ROOT / p).write_text(files[p], encoding="utf-8")
    for e in t01 + e2:
        print("LỖI:", e)
    print(f"T01: {seen} SVI khớp startup-config; overlap {'không' if not t01 else 'CÓ'}; đủ cho 2030: {ok}")
    print(f"{len(files)} file, {len(stale)} {'lệch' if a.check else 'đã ghi'}")
    return 1 if t01 or e2 or not ok or (a.check and stale) else 0


if __name__ == "__main__":
    sys.exit(main())
