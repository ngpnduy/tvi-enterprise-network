# Thiết kế công nghệ nâng cao

**Trạng thái: khung tài liệu chưa hoàn thiện.** Phạm vi đã chốt ở phần 2 của kế hoạch; nội dung dưới đây là các đầu ra cần bổ sung, không phải mô tả triển khai đã hoàn tất.

## SD-WAN và MPLS — Người 3

Bổ sung sơ đồ transport, policy chọn đường, local breakout, dự phòng và vị trí MPLS nếu dùng thực tế. Nêu rõ lab dùng BGP/IPsec, không có SD-WAN controller hay MPLS forwarding.

## ZTNA/SASE/NGFW — Người 4

Bổ sung luồng xác thực identity, quyền ứng dụng, enforcement point, đối chiếu với ACL/segmentation đang triển khai. Không tuyên bố có IPS/TLS inspection/identity-aware access từ ACL đơn thuần.

## Wireless — Người 4, Người 2 đối chiếu VLAN

Bổ sung vị trí WLC/AP, bảng SSID–VLAN, luồng 802.1X/RADIUS và CAPWAP, phân tách Guest/Corp/IoT. Không có test RF, roaming hoặc AP join thực tế trong phạm vi này.

## EVPN — Người 3, Người 1 hỗ trợ

Bổ sung fabric/VNI/VTEP/underlay/control plane. Nếu nhánh giới hạn được kích hoạt, dẫn tới kết quả trong `../lab/environment.md` và ghi rõ phần không triển khai.
