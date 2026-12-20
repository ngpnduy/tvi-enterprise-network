# TVI-Final-Integrated: capacity và trạng thái DC

**Cập nhật sau khi owner đóng N2-dev:** đã tạo [TVI-Final-Integrated](final-integrated-handoff.md), 48 node/77 link, đang đóng. Số đo và trạng thái N2-dev đang chạy bên dưới là snapshot lúc 09:10; không phải trạng thái live sau khi tạo. Các giới hạn boot/DC và bước nạp cấu hình vẫn còn.

Kiểm tra khoảng **09:10 ngày 20/12/2026, giờ Việt Nam**. [Snapshot số đo](../tests/evidence/host/final-integration-capacity-2026-12-20.json). Chưa tạo hoặc bật project tích hợp trong lượt kiểm tra này; các project cũ giữ nguyên.

| Lớp giới hạn | Số đo |
|---|---|
| Windows | 15,71 GiB RAM dùng được, còn trống 3,95 GiB |
| WSL đang chạy | Tổng 7,61 GiB, available khoảng 4,23 GiB |
| GNS3 service | Cap 4 GiB; dùng khoảng 2,94 GiB; còn khoảng 1,06 GiB trong cap |
| N2-dev hiện tại | HQ 4 switch + SRV01 và client đang chạy; toàn graph 34 node/49 link |

Không cộng RAM trống Windows, available WSL và headroom GNS3: đây là các lớp giới hạn dùng chung bộ nhớ vật lý. Swap/pagefile không thay cho ngân sách RAM để chạy đồng thời mọi VM. Current memory.events không ghi oom_kill; đây không phải bảo đảm module mới sẽ đủ RAM.

## vEOS và M4-DC-2leaf-ready

- Có `veos-4.29.2F-community.qcow2` (548.929.536 byte) và `Aboot-veos-community.iso` (6.291.456 byte). EOS 4.29.2F là nhãn nguồn, chưa xác nhận bằng show version của guest chạy hoàn chỉnh; Aboot 8.0.1 đã thấy trên console trong evidence cũ.
- Project `M4-DC-2leaf-ready` đang đóng: 2 leaf, mỗi node 2048 MiB/2 vCPU, và 2 VPCS; 3 link PoC.
- [Lần thử gần nhất có evidence](../tests/evidence/host/dc-2leaf-host-readiness-2026-12-10.json) mới boot một leaf tới Aboot/kernel rồi guard dừng vì Windows free RAM xuống dưới 1400 MiB. Log LEAF01 dừng ở mốc đó; LEAF02 chưa có qemu log trong project.
- **Chưa đạt boot hai leaf, chưa chạy EVPN.** Tên project “ready” không phải kết quả nghiệm thu.

## Phương án một project, nhiều lượt demo

Giữ toàn bộ topology trong một project là phù hợp cho thuyết trình. Bật cụm nào phải bật cả dependency của luồng đang demo, không chỉ các node có tên module. Đặc biệt DHCP HN/DN cần SRV01 và relay/định tuyến/WAN hoạt động.

1. Owners chốt và lưu mốc cấu hình mới nhất của N2-dev, rồi host tạo bản **TVI-Final-Integrated** riêng từ snapshot đã dừng. N2-dev đang hoạt động nên không lấy live guest disks làm bản sao nhất quán. Backup 20:02 cũ có 32 node, trong khi graph hiện tại đã có 34 node.
2. Bổ sung DC theo link-map và phạm vi N3 xác nhận; phân biệt PoC 2 leaf với fabric 2 spine + 2 leaf. Services/security/QoS còn cần xác nhận cấu hình đã nạp và evidence, không tự đạt khi chuyển vào cùng topology.
3. Demo HQ/services/security/automation trước; chuyển WAN/chi nhánh theo lượt và giữ các node cung cấp dependency. Demo có ghi VLAN/AAA phải có checkpoint rollback, không đưa trạng thái sandbox chưa review vào baseline cuối.
4. Dành lượt DC riêng: các cụm khác được owner kết thúc trước, đo lại RAM, đặt cap phù hợp rồi thử có guard. Chưa đủ cơ sở bảo đảm cặp leaf boot được với ngân sách hiện tại.

N2-dev hiện có tổng guest RAM cấu hình **19 GiB** nếu bật hết, gồm cả 3 switch LAB. Thêm PoC 2 leaf là **23 GiB** trước overhead. Bỏ 3 switch LAB vẫn khoảng **20 GiB**, vượt RAM vật lý hiện có. Fabric 4 vEOS riêng đã yêu cầu 8 GiB guest RAM, vượt tổng RAM WSL hiện tại trước overhead; bật từng module không tự giải quyết được yêu cầu chạy đồng thời cả fabric đó.

**Kết luận:** có thể tổ chức chung một topology và chuyển cụm theo kịch bản; không bật thêm DC vào HQ đang chạy. Boot DC/EVPN vẫn là blocker cần thử riêng và chốt phạm vi với N3. N5-Step9-Demo đã được chuẩn bị độc lập, đang đóng; xem [bàn giao sandbox](n5-step9-demo-handoff.md).
