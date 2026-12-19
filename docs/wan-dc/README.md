# WAN + Data Center — Người 3

Mọi cấu hình WAN/ISP/DC được sinh bởi `configurations/generator/gen_wan_dc.py` **từ design-v1** (`design/ip-plan.csv`, `design/link-map.csv`). Người 1 đổi design → chạy lại `design/tools/gen_design.py` rồi `gen_wan_dc.py`, cấu hình tự cập nhật.

| Việc | Đầu ra | Trạng thái | Còn phải làm trên lab |
|---|---|---|---|
| N3.1 Image/khả năng (Mốc 1) | `N3_image_feasibility.md` (image/version, RAM, F1–F10, rủi ro R1–R13, cây quyết định EVPN), PoC `lab/modules/dc/poc-2node/` | Sẵn sàng chạy | **Gấp:** chạy F7–F8 và chốt EVPN (đã trễ mốc 03/12) |
| N3.2 Lab edge–ISP–edge (Mốc 2) | `configurations/isp/`, `configurations/{hq,hanoi,danang}/*EDGE*_intended.cfg`, `lab/modules/wan/` | Cấu hình dự kiến, qua kiểm tra nhất quán | Nạp IOSv, chạy F1–F6, T06 |
| N3.3 Nối site, dự phòng, interface/MTU cho Người 4 | Tunnel A/B, LP 200/150, conditional aggregate, default có điều kiện; `N3_wan_design.md`, `N3_handoff.md` | Cấu hình dự kiến | Nối DIST khi Người 1/2 bật Gi1/1–1/2 |
| N3.4 Fabric 2 spine/2 leaf | `configurations/dc/`, `N3_dc_evpn_design.md`, `lab/modules/dc/` | Cấu hình dự kiến | Theo quyết định EVPN; chạy T11 |
| N3.5 Failover, breakout, evidence, report | `tests/procedures/N3_wan_dc_tests.md`, test-matrix T06/T07/T11/T16, `docs/report-info/N3_wan_dc_section_EN.md`, SD-WAN/MPLS + EVPN trong `docs/advanced-design.md` | Thủ tục + nháp báo cáo | Chạy T07, chép evidence, điền `[EVIDENCE PENDING]` |
| Review design-v1 (checklist §6) | `N3_handoff.md` §1, snippet phía DIST `N3_dist_side_snippets.cfg` | Đã review | Người 1 sửa port ISP-A Gi1/0→Gi0/4, chốt N1.4 |

Không mục nào đã PASS: chưa có evidence thiết bị.
