# Review wireless phía LAN (Người 2, 19/12/2026)

Đối chiếu [docs/wireless-design.md](wireless-design.md) với `design/ip-plan.csv`, D16, link map và cấu hình ACC hiện tại. Đây là review thiết kế theo D05, không có AP/WLC trong lab.

## 1. VLAN, site, subnet

Khớp. 12 subnet Corp/Guest (VLAN 10, 20, 30, 40 × 3 site) trong bảng của Người 4 trùng từng dòng với IP plan. IoT zone cũng đúng: HQ chỉ có 50 và 150, HN và ĐN có thêm 151 và 152. Không SSID nào dùng VLAN 60, 70, 99 hay 999.

Phần này còn chờ Người 1 xác nhận, vì Người 1 giữ IP plan.

## 2. Cổng AP trên ACC

| Mục | Ý kiến Người 2 |
|---|---|
| Kiểu cổng | Trunk 802.1Q vì dùng local switching. Allowed list chỉ gồm VLAN của AP group đó: văn phòng 10, 20, 30, 40; kho/IoT thêm 50 và 150–152 theo site. Không cho 70, 99 |
| VLAN quản trị AP | **Cần Người 1 chốt.** IP plan chưa có VLAN hay dải cho AP. Theo D16, native 999 không mang dữ liệu, nên AP phải dùng management có tag. Nếu nền tảng AP chỉ hỗ trợ management untagged thì cổng AP cần ngoại lệ D16 (native = VLAN quản trị AP), và ngoại lệ này phải ghi vào decisions |
| Port security | Không dùng mức 2 MAC như cổng PC. Đề xuất không bật port security trên trunk AP. Kiểm soát client bằng 802.1X/WLC, còn số MAC theo dõi bằng giám sát |
| DHCP snooping | Cổng AP để **untrusted**, vì DHCP server chỉ nằm sau uplink DIST. `ip dhcp snooping limit rate 15` hiện dùng cho cổng PC là quá thấp với AP có nhiều client. Đề xuất khoảng 100 gói/giây, đo lại khi có số client thực |
| DAI | Cổng AP **untrusted**. Client wireless lấy DHCP nên có binding, chỉ bật DAI cho VLAN đã có lease thật (giống gate T09) |
| RA guard / DHCPv6 guard | Thiết kế đúng hướng, nhưng IOSvL2 trong lab không gắn được RA guard ([RA_guard_2026-12-18.md](../tests/evidence/lan/RA_guard_2026-12-18.md)). Trên thiết bị thật, cổng AP dùng `device-role host` |
| STP | Cổng AP để `portfast edge trunk` và BPDU guard, vì AP không chạy STP |

## 3. Điểm cần sửa hoặc ghi rõ trong bản thiết kế

1. Ghi VLAN quản trị AP (mục 2) ngay khi Người 1 chốt. Hiện câu "VLAN quản trị AP theo thiết kế nền tảng" chưa đủ để cấu hình trunk.
2. Cấu hình T09 hiện giới hạn DHCP 15 gói/giây trên mọi cổng access user. Khi thêm cổng AP phải dùng giá trị riêng, không lấy lại từ `gen_t09_allvlans.py`.
3. Mục "không copy giới hạn port-security 2 MAC" đúng. Đề xuất ghi luôn là không bật port security trên cổng AP, để người cấu hình không tự đặt một số tùy ý.

Không có lỗi về VLAN/subnet. Phần Người 2 trong phiếu T16 coi như đã review, chỉ còn quyết định VLAN quản trị AP.
