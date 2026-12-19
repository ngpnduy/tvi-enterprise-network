# TVI · Hồ sơ chuẩn bị viết báo cáo

Đối chiếu ngày 19/12/2026, main và origin/main tại ee4bea44e3dda546d06c463268e51477c134b916. Trang tính từ trang đầu của Assignment 2 - Large Enterprise Network Design and Implementation.pdf. Đây là ghi chú nội bộ. Chưa có kết luận về điểm hoặc bản nộp cuối.

Bổ sung Step 9 trên nhánh N5 ngày 19/12. Các số liệu ngoài Step 9 vẫn thuộc lần rà soát gốc. Xem [bảng đối chiếu mới](../N5-Step9-review.md).

## Đọc nhanh

- [R01_R23.csv](R01_R23.csv) nối 23 yêu cầu nội bộ với trang đề liên quan, người phụ trách và việc cần làm. Các trang này là đối chiếu bổ sung cho cột TBD của nhóm.
- [IP_CAMPUS.md](IP_CAMPUS.md) liệt kê 29 VLAN theo site và pool mẫu. [KIEM_KE_SWITCH.csv](KIEM_KE_SWITCH.csv) kiểm tra từng startup trên Git, 1 là có và 0 là không.
- [TU_LIEU_REPORT.md](TU_LIEU_REPORT.md) chỉ nơi lấy số liệu, ảnh cần thu và cách diễn tập. Các đường dẫn nguồn tính từ gốc repo ở commit trên.

Theo tests/test-matrix.csv, riêng T01–T16 có 6 PASS (02, 04, 05, 09, 12, 13), T03 FAIL, T14 BLOCKED và 8 NOT_RUN (01, 06, 07, 08, 10, 11, 15, 16). T16 là rà soát thiết kế. Không quy đổi tỷ lệ này thành điểm. Các kiểm tra M4-Hxx được quản lý riêng.

## Mười bước triển khai · trang 3–4 · mỗi bước 1 điểm

| Bước | Căn cứ có thể dùng | Phần cần hoàn thiện |
|---|---|---|
| 1. Nhu cầu và topology | design/diagrams/logical-topology.drawio, design/link-map.csv, R01–R23 | N1 đối chiếu dây thực tế, bổ sung biên ISP, vùng tin cậy và sơ đồ vật lý. Phân biệt node đang chạy với thiết kế dự kiến. |
| 2. VLSM và IPv6 | 170 dòng IP, 81 liên kết, 58/58 địa chỉ cặp IPv4 và IPv6 trên SVI DIST khớp các bản startup | T01 còn mở. Sửa giả định quy mô bên dưới, thống nhất DHCP, đối chiếu cả Lo0, WAN và cấu hình cuối. |
| 3. VLAN, trunk, STP, LACP | T02 PASS trong điều kiện ngắt cả hai đầu một dây. Rapid PVST+, Po1, VLAN 999 | Đính kèm root/secondary, danh sách VLAN trên trunk và cổng trống shutdown. Giữ kết quả lỗi khi chỉ ngắt một đầu. |
| 4. Gateway và dịch vụ | T04 PASS tại ba site. T03 HSRP IPv4 thành công hai lượt | T03 tổng thể FAIL. VRRP chuyển vai trò nhưng mất chuyển tiếp IPv6 khi DIST02 ngừng. Giữ D11. T15 dự phòng SRV02 chưa đo. |
| 5. OSPF | T05 PASS theo phép đo campus, OSPFv2/v3 area 0 | Lập bảng nguồn–đích cho mọi Lo0 nội site đang triển khai, ghi passive trên SVI người dùng. Không suy rộng từ EDGE01 sang EDGE02. |
| 6. BGP và WAN | Có tunnel chính HQ–HN và HQ–DN, route gộp, bộ đếm IPsec | T06 thiếu kiểm chứng đầy đủ eBGP biên ISP, đường B và hai chiều. T07 cần thử sự cố và local breakout. IPsec đáp ứng một lựa chọn overlay ở bước 6. T11 EVPN của DC vẫn cần chốt riêng theo tr. 2. |
| 7. ACL, PAT, bảo mật L2 | T09 PASS có giới hạn. Có mẫu cấu hình N4 | T08 kiểm tra Guest, Corp, IoT, quản trị cả hai họ IP. T07 chứng minh PAT bằng translation và lưu lượng thực. HTTP đang bật trong 12 bản startup. |
| 8. QoS | Có chính sách và thử riêng trên Linux | T10 chưa chứng minh ưu tiên VoIP trên WAN. Đo trước và sau khi bật chính sách dưới cùng mức tải, lưu đánh dấu và bộ đếm hàng đợi. |
| 9. Automation | T12, T13 PASS. Inventory, getpass, Netmiko, bản chụp có thời gian và xử lý lỗi | Tr. 9, 15, 18, 23–24. Đã có log chung và chế độ AAA riêng. Đã thử VLAN 998 và AAA local trên HQ-ACC02 ngày 20/12 (AAA lưu thủ công). Cần xác nhận host điều khiển trong lab và chụp hai đầu trên toàn bộ thiết bị triển khai. |
| 10. Xác minh và tài liệu | Có đoạn nội dung tiếng Anh, bằng chứng CLI và kiểm tra restore | Cần ảnh có ngữ cảnh, trace liên site, sơ đồ vật lý, hồ sơ cấu hình thực và demo đo giờ. Chốt T14 sau thay đổi HN. |

## Quy mô cần giải trình · trang 1, 3 và 6

Giả sử mỗi người cần một lease đồng thời tại VLAN 10, 20 hoặc 30. Không cộng điện thoại, khách, IoT hoặc hai bản ghi DIST của cùng VLAN. Pool tính theo mẫu Kea SRV01, chưa đo số lease thực tế.

| Site | Người dùng tối thiểu | Host đang giả định | IP động 3 VLAN | Chênh với tối thiểu |
|---|---:|---:|---:|---:|
| HQ | 2.000 | 950 | 1.726 | −274 |
| Hà Nội | 1.500 | 680 | 1.086 | −414 |
| Đà Nẵng | 500 | 600 | 1.342 | +842 |
| Tổng | 4.000 | 2.230 | 4.154 | +154 |

Dư tại Đà Nẵng không bù cho HQ và Hà Nội. Ngay cả khi tổng đủ, từng phòng ban có thể hết địa chỉ. N1 cần thống nhất phân bổ người theo site/phòng, số thiết bị mỗi người và mức đồng thời. Tính lại từng pool cho hiện tại và 10.000+ người năm 2030. Có thể giữ lab thu nhỏ và trình bày riêng phương án mở rộng có bảng subnet kiểm chứng. Nếu giữ tỷ lệ 50/37,5/12,5%, mốc 10.000 tương ứng 5.000/3.750/1.250 người trước dự phòng. Đây là kịch bản đề xuất.

- IoT có 10 vùng /21, giả định 1.000 thiết bị/vùng. Nếu giữ trần này cần vùng mới khi vượt 10.000. Ghi rõ phân bố tải kho Đà Nẵng.
- Pool trong ip-plan bắt đầu ở địa chỉ mạng +11 tại các VLAN người dùng, Kea dùng +21. Chốt vùng tĩnh và đồng bộ nguồn sinh, giữ nguyên IP lab đến khi duyệt. Một lease .21 riêng lẻ không xác định đầu pool.
- D08 mô tả dự trữ 10.S.128.0/17. Tại HQ phải loại 10.10.200.0/21 dành cho DC khi tính phần còn trống. Không phát hiện đụng địa chỉ đã cấp trong lần chạy bộ sinh.
- 10/40 Gbps và 99,99% là mục tiêu. Không suy ra SLA từ vài lần ping hoặc từ tốc độ cổng ảo.

## Rubric báo cáo tiếng Anh · trang 6–8

| Trọng số | Tư liệu nhóm cần chuẩn bị |
|---|---|
| 10% · Kinh doanh | Bảng vấn đề → lựa chọn → chỉ số. Gắn hybrid với ZTNA, SaaS với breakout, AI với fabric, kho với Wi-Fi và phân vùng IoT. |
| 15% · Sơ đồ | Hai hình độ phân giải cao, có ID thiết bị, cổng, subnet, VLAN, ranh giới ISP, trust zone và chú giải trạng thái triển khai. |
| 15% · Địa chỉ | Bảng campus kèm Lo0, P2P, DC và WAN. Giải thích VLSM, route gộp, /48 mỗi site và /64 mỗi VLAN. Đính kèm phép tính tăng trưởng. |
| 20% · Lý do chọn giao thức | Nêu yêu cầu, lựa chọn, phương án khác, đánh đổi và bằng chứng. So sánh STP với LACP, HSRP với VRRP, OSPF nội bộ với BGP liên site, IPsec WAN với mục đích EVPN tại DC. |
| 15% · Security, QoS, automation | Ma trận luồng được phép/bị chặn, ranh giới tin cậy, EF/AF31 và log trước/sau. Phân biệt ACL theo VLAN với kiểm soát từng workload. |
| 15% · Xác minh, failover | Ảnh CLI kèm hostname, nguồn, đích, thời điểm, số gói, thời gian khôi phục và giới hạn. Tr. 8 cảnh báo trừ tới 10 điểm nếu demo không tái hiện được kết quả. |
| 10% · Trình bày, tính nguyên bản | Một PDF tiếng Anh, mục lục, số trang, chú thích hình và trích dẫn. Thành viên trực tiếp kiểm tra và viết lại theo kết quả của mình. |

## Thứ tự xử lý đề xuất

1. **Làm ngay, không cần bật lab.** N1 chốt T01 và sơ đồ. N1/N3 thống nhất cổng ISPA-R01 nối INET-SRV01 (link-map Gi1/0, mẫu IOSv Gi0/4), sửa nguồn sinh rồi kiểm lại. N3/N4 trình thiết kế T16 để N1/N2 nhận xét. N5 đã kiểm tra log chung trên ba lượt preview. Chốt phạm vi AAA, chụp tất cả node và thử tạo/đổi tên VLAN trên bản sao có console dự phòng.
2. **Ưu tiên thời gian GNS3 cho phần chấm trực tiếp.** N3 chạy T06 trước T07 cùng N4. N4 thu PAT và T08, sau đó T10 khi đường WAN ổn định. N2/N4 xác minh tắt HTTP/Telnet và SNMPv1/v2c, chứng minh SSHv2, HTTPS và SNMPv3 theo tr. 23. N4 kiểm tra relay trước T15. N3/N1 ghi quyết định T11 và mọi giới hạn nếu không chạy được.
3. **Chốt sau thay đổi cuối.** Mỗi người xuất startup thật. N4 xuất dự án, N5 kiểm tra T14 trên bản nhập tách biệt, N2 rà lại HN. N1 kiểm tra hình và nguồn. Nhóm diễn tập demo trước khi xác nhận trạng thái. Không sửa kết quả FAIL thành PASS chỉ vì đã giải thích nguyên nhân.

### Hai điểm cần hỏi giảng viên

Trang 5 còn yêu cầu client/server, giao thức tự thiết kế, sequence truyền tin và tệp, README và một trang phản tư. Xác nhận phần nào áp dụng cho đồ án mạng và liệu sơ đồ DHCP/DNS, Netmiko có được chấp nhận. Không tự nhận đã xây giao thức riêng. Trang này cũng in hạn gợi ý 17/11/2026, cần xác nhận hạn thực trên LMS.

## Kiểm tra lặp lại trên bản trích xuất main

[KIEM_TRA_OFFLINE.txt](KIEM_TRA_OFFLINE.txt) lưu đầu ra. Bộ sinh IP/link khớp CSV, bộ sinh WAN/DC kiểm 12 mẫu với cảnh báo cổng ISP-02, bộ sinh N4 kiểm 56 tệp. Tổng 48 kiểm thử phần mềm đạt (22 automation, 9 N4, 17 validator). acceptance.py không báo thiếu ID hay đường dẫn bằng chứng theo quy tắc script, nhưng --require-pass trả 1. validate_member4.py --require-ready trả 2. Cần N4 xác nhận lại hồ sơ host, các mục M4-H02/03/07/09 còn BLOCKED. Đây là trạng thái hồ sơ, không phải phép đo máy chủ trực tiếp.

Lưu ý T02 dùng Suspend link trong GNS3. Nếu demo đòi lệnh shutdown trên đường core, diễn tập riêng với hai đầu cùng member trước khi chọn kịch bản đó.
