# TVI-Final-Integrated — bàn giao topology

Đã tạo **`TVI-Final-Integrated`**, UUID **`e4f3df65-a9d2-4bb0-b2e0-e39278559062`** trên GNS3 **2.2.61**, server **`100.119.42.5:80`**, qua Tailscale. Project **đóng**, auto-open/auto-start tắt; chưa bật guest để kiểm thử trong lượt tạo này.

## Thành phần

| Cụm | Đã có trong project |
|---|---|
| LAN | 12 switch HQ/HN/DN và client/Guest/IoT/Phone dạng VPCS |
| WAN | 6 EDGE, ISP-A và ISP-B; đủ dây vật lý theo link-map |
| Services | SRV01 kế thừa trạng thái đã lưu từ N2-dev; SRV02 mới |
| Internet test | Linux TVI-INET-SRV01 mới, nối ISP-A |
| DC | 2 spine + 2 leaf vEOS, 2 DCHOST VPCS; fabric, boundary HQ và OOB management |
| Automation | Giữ MGMT-CLOUD → HQ-ACC01 Gi2/0/VLAN 99. AUTO01 được biểu diễn bằng đường quản trị host hiện có, không tạo guest trùng IP `.20` |
| Security/QoS | Kế thừa cấu hình đã lưu của thiết bị nguồn; file repo được đặt trong thư mục project `integration-configs/` để owners nạp/review phần còn thiếu |

Tổng **48 node / 77 link**; đã đối chiếu đủ 77 dòng link vật lý canonical, không có xung đột cổng. Các Tunnel trong thiết kế là cấu hình logic trên router, không tạo dây GNS3 giả cho Tunnel.

Project được dựng từ **export mới của N2-dev sau khi đã đóng**, không dùng lại archive 20:02 cũ. Năm node lab mẫu PC1/PC2/LAB-DIST01/02/LAB-ACC01 chỉ được bỏ khỏi bản clone; các project cũ không bị xóa.

[Manifest/checksum và kiểm tra](../tests/evidence/host/TVI-Final-Integrated-2026-12-20.json) ghi:

- Startup và native NVRAM của **16 Cisco kế thừa** khớp nguồn.
- Topology và saved node files của **16 project cũ** có hash trước/sau không đổi.
- 8 image/ISO cần cung cấp riêng; hai seed ISO Linux mới chứa dữ liệu cấp quyền nên giữ riêng.
- Baseline export đạt CRC; tải qua API có đăng nhập khớp SHA-256, project vẫn đóng.

**Lưu ý interface ISP:** `ISP-02` trong canonical ghi Gi1/0; trên template IOSv sáu cổng, adapter 4 là **Gi0/4**. Người 3 dùng tên interface thực tế khi nạp cấu hình ISP/INET.

## Phần chưa được coi là hoàn tất

Các node mới gồm EDGE02, ISP-B, SRV02, INET server, vEOS và các client bổ sung **chưa được nạp cấu hình vai trò hoặc boot-test**. Hai Linux mới có cloud-init chuẩn bị tài khoản console `labadmin`, NIC `lab0` chưa đặt IP; credential ở file private được ghi trong manifest. Cài package và cấu hình dịch vụ/HA thuộc bước triển khai tiếp theo.

File trong `integration-configs/` chỉ là bản staging, không được tự động áp vào thiết bị. Không suy PASS Services HA, Security, NAT, QoS, WAN failover, EVPN hoặc automation ghi VLAN/AAA từ việc đã có topology. Phone VPCS là endpoint logic, không thay Linux traffic generator của T10.

SSH/host-key phải kiểm tra lại khi mở bản mới, đặc biệt lịch sử HN-ACC01. Host không tạo lại khóa hoặc lấy thay đổi RSA chưa lưu của bản T14 để ghi vào nguồn. Bản T14 và sandbox N5 vẫn giữ nguyên.

## Checkpoint khôi phục

Archive riêng: `lab/runtime/final-integrated-20261220T023703Z/TVI-Final-Integrated-baseline-private.gns3project`.

```text
SHA-256: a15b4e1187b8a58663a3caa695f19bc8adb73a5ea631730c030d5c48a8ca999b
```

Tải bằng credential GNS3 đã cấp; curl hỏi password:

```bash
curl --fail --user GNS3_USERNAME --output TVI-Final-Integrated-baseline-private.gns3project \
  'http://100.119.42.5:80/v2/projects/e4f3df65-a9d2-4bb0-b2e0-e39278559062/files/integration-artifacts/TVI-Final-Integrated-baseline-private.gns3project'
```

Archive chứa cấu hình thật/NVRAM, không đưa lên Git. Base images và seed ISO không kèm trong archive; giữ đúng file/hash của manifest khi chuyển host. Credential Linux mới giữ trong thư mục private của lượt tạo, không trong repo.

## Vận hành demo

Chỉ bật bản này khi các bản có IP/MAC trùng đã đóng. Chọn từng cụm theo kịch bản và đủ dependency: ví dụ DHCP chi nhánh cần SRV01 cùng relay/định tuyến/WAN thực sự hoạt động. Tổng guest RAM cấu hình **29 GiB**, không bấm Start all trên host 16 GB.

DC fabric riêng có 4 vEOS/8 GiB guest, vượt tổng WSL hiện tại trước overhead. Boot hai leaf/EVPN còn blocker; không coi việc đóng các cụm khác là đủ để bảo đảm full fabric chạy được. [Capacity và giới hạn](final-integration-capacity-2026-12-20.md). Các thao tác VLAN/AAA cần checkpoint/console recovery, chỉ chuyển kết quả đã review vào bản nghiệm thu cuối.
