# Module DC EVPN-VXLAN — Người 3 (N3.1 PoC, N3.4 fabric)

## B13 · Dùng project đã chuẩn bị

Mục tiêu là cho hai VPCS cùng VLAN 110 liên lạc giữa hai Leaf qua một đường nối lớp 3. OSPF cung cấp đường tới Loopback, EVPN trao đổi thông tin MAC và VXLAN mang frame Ethernet. Bài này thử hai Leaf trước khi thêm spine.

[Kiểm kê ngày 10/12](../../../tests/evidence/host/host-modules-final-2026-12-10.json) ghi project GNS3 `M4-DC-2leaf-ready` gồm bốn node. Mở project này nếu còn trên server. Không chạy lại script dựng host. Dùng bản sao riêng nếu project đã có cấu hình cần giữ. Dây và IP ở bảng bên dưới.

1. Hoàn tất kiểm tra WAN, lưu các thay đổi đã xác minh rồi dừng node WAN của mình. Không mở đồng thời lab tích hợp và DC.
2. Kiểm tra RAM **Windows host** trước và trong khi bật từng Leaf. [Lần trước](../../../tests/evidence/host/windows-dc-memory-2026-12-10.json) RAM trống xuống 1265 MiB, thấp hơn ngưỡng dừng 1400 MiB khi mới chạy một Leaf. Số liệu free trong WSL không thay thế số liệu Windows. Giữ cơ chế bảo vệ. Nếu host thiếu RAM, dừng module, ghi F7 BLOCKED và chuyển sang B14–B16. Không bật bốn vEOS trên máy ảo 7,6 GiB.
3. Trên LEAF01 kiểm tra `show version`, `show interfaces status` và `show running-config` tại console. Không chia sẻ bản running thô. Nếu máy mới ở ZeroTouch, làm theo hướng dẫn boot ở dưới. Xác minh hai lần boot cho F7. Bật LEAF02 khi host đủ RAM, kiểm tra tương tự.
4. Trên Mac từ gốc repo, chạy từng dòng, dán ngay vào đúng console ở dấu nhắc #. Kiểm tra lỗi trước khi lưu và reload riêng từng Leaf. Không dán cấu hình fabric bốn node vào PoC.

```sh
.venv/bin/python lab/tools/console_steps.py dc LEAF01 config | pbcopy
.venv/bin/python lab/tools/console_steps.py dc LEAF02 config | pbcopy
```

5. Đặt IP trên hai VPCS như bảng dưới. Ping từ DCHOST01 tới 10.10.204.12 và chiều ngược lại để học MAC. Nếu cần bằng chứng gói tin, capture đường Ethernet1 trong lúc ping, lọc `udp.port == 4789` và kiểm tra VNI 10110.
6. Lấy lệnh kiểm tra cho mỗi Leaf bằng `.venv/bin/python lab/tools/console_steps.py dc LEAF01 check | pbcopy` và đổi thành LEAF02. Kỳ vọng một OSPF FULL, một peer EVPN Established, MAC từ xa qua VTEP .34 tại Leaf01 và .33 tại Leaf02. Ping đơn lẻ chưa đủ. Lưu trích đoạn đã che thông tin nhạy cảm trong tests/evidence/dc/. F8 đạt chỉ xác minh PoC, không bao gồm failover spine hoặc biên HQ của T11.

## Bước 1 — PoC 2 node (chốt quyết định EVPN, F7–F8)

| Node | Template | RAM | Cấu hình |
|---|---|---|---|
| TVI-HQ-LEAF01, TVI-HQ-LEAF02 | vEOS-lab (Aboot CD-ROM + disk IDE, NIC e1000) | 2048 MB, 2 vCPU | `poc-2node/*_poc.cfg` |
| TVI-HQ-DCHOST01, DCHOST02 | VPCS | — | `ip 10.10.204.11/24 10.10.204.1`, `ip 10.10.204.12/24 10.10.204.1` |

Dây: LEAF01 Ethernet1 ↔ LEAF02 Ethernet1 (chỉ trong PoC); DCHOST01 ↔ LEAF01 Ethernet4; DCHOST02 ↔ LEAF02 Ethernet4.

Lần boot đầu: đăng nhập `admin`, `zerotouch cancel` (máy tự reload). Sau đó `configure`, dán cấu hình, `end`, `write memory`, `reload` (một lần, cho `service routing protocols model multi-agent`). Management1 cần nối VLAN 99 mới SSH được; PoC có thể làm hoàn toàn qua console.

## Bước 2 — Fabric 2 spine + 2 leaf (theo link-map)

| A | Port | B | Port | Link |
|---|---|---|---|---|
| SPINE01 | Ethernet1 | LEAF01 | Ethernet1 | DC-FAB-01 |
| SPINE01 | Ethernet2 | LEAF02 | Ethernet1 | DC-FAB-02 |
| SPINE02 | Ethernet1 | LEAF01 | Ethernet2 | DC-FAB-03 |
| SPINE02 | Ethernet2 | LEAF02 | Ethernet2 | DC-FAB-04 |
| LEAF01 / LEAF02 | Ethernet4 | DCHOST01 / DCHOST02 | eth0 | DC-ACC-01/02 |
| LEAF01 / LEAF02 | Ethernet3 | HQ-DIST01 / HQ-DIST02 | Gi1/3 | DC-BND-01/02 (chỉ khi tích hợp) |
| SPINE01…LEAF02 | Management1 | HQ-ACC02 | Gi2/0–2/3 | VLAN 99 (khi tích hợp) |

Cấu hình: `configurations/dc/*_intended.cfg`. Khi chạy riêng, Ethernet3 và Management1 để trống: OSPF VRF không có neighbor là bình thường; T11 bước 1–6 vẫn chạy được.

Bốn vEOS cần riêng 8192 MiB trước chi phí hệ điều hành và QEMU. Cần tăng tài nguyên hoặc đổi nền tảng trước khi thử fabric đầy đủ.
