# Quyết định thiết kế

Nguồn chuẩn: [task_assignment.md](../task_assignment.md), phần 2–3. Người 1 cập nhật khi có thay đổi; không có thay đổi nào mặc định được xem là đã triển khai.

| ID | Quyết định | Trạng thái |
|---|---|---|
| D01 | GNS3/server x86, lab chung và module thử riêng | Đã chọn; môi trường chưa kiểm tra |
| D02 | Python + Netmiko + PyYAML; inventory duy nhất ở automation/inventory.yaml | Đã chọn; chưa triển khai |
| D03 | Campus dual-stack, STP/LACP/FHRP, OSPF, WAN BGP/IPsec, NAT/ACL/QoS | Triển khai trong lab |
| D04 | EVPN-VXLAN fabric nhỏ; kiểm tra khả thi trước cuối 03/12 | Ưu tiên triển khai; nhánh giới hạn theo kế hoạch |
| D05 | SD-WAN/MPLS, ZTNA/SASE/NGFW, wireless/WLC/CAPWAP/dynamic VLAN | Thiết kế-only; không triển khai sản phẩm/controller/RF |
| D06 | Segmentation theo VLAN/ACL, không agent theo workload | Triển khai phần mạng, ghi giới hạn micro-segmentation |
| D07 | Client–server trang 5 là nội dung Assignment 1 | Ngoài phạm vi; người dùng xác nhận |

## Nhật ký thay đổi

| Ngày | Thay đổi và lý do | Người phụ trách | File/test bị ảnh hưởng |
|---|---|---|---|
| 30/11/2026 | Khởi tạo phạm vi và cấu trúc dự án | Nhóm | task_assignment.md |
