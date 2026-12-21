# Member 4 — chốt phiên 21/12/2026

Đã pull `main` tới `eba931b` trước khi làm. Phiên dừng theo yêu cầu owner; không còn tiến trình triển khai ACL chạy nền. **Chưa chốt nghiệm thu T08/T10, chưa export bản tích hợp cuối.**

Kiểm tra cuối phiên: `python3 -m unittest discover -s tests/offline -v` đạt **38/38** trên Ubuntu WSL; đây là kiểm tra offline, không thay cho nghiệm thu runtime. `git diff --check` đạt.
Evidence công khai đã chuẩn hóa whitespace cuối dòng; số liệu và nội dung lệnh giữ nguyên, bản gốc còn trong runtime riêng.

## Đã làm

- Kết nối và lưu cổng HQ-QOS01 → HQ-ACC02 Gi3/0, HN-QOS01 → HN-ACC02 Gi2/1, VLAN60. Hai probe có IP theo dải tĩnh D10; ping qua WAN 5/5 mỗi chiều. Giữ nguyên bốn dây quản trị DC trên HQ-ACC02 Gi2/0–Gi2/3.
- Áp dụng, kiểm tra và lưu LLQ/marking trên HQ/HN EDGE01. Chạy đủ ba lượt A không bulk, B FIFO có bulk, C LLQ có bulk qua IPsec thật. Máy nhận thấy EF46/AF31=26; đã thu jitter, loss, throughput và counter nghẽn. **T10 FAIL**: voice loss A51.4%, B78.089%, C71.067%; baseline đã lỗi, C chưa đạt tiêu chí. [Bảng đo và raw evidence](../tests/evidence/qos/T10_2026-12-21.md). FIFO đã gỡ, LLQ đã khôi phục và lưu.
- Bổ sung công cụ đo DSCP thực nhận và UDP payload throughput; comparator giữ tương thích log cũ. Cập nhật cổng probe trong quy trình để không chiếm cổng DC/PHONE60.
- Chạy T08 HN trên hai DIST và bốn client. Log đầu báo16/20, **không phải16 trường hợp được nghiệm thu**: các kết quả deny IPv4 của IoT chưa có địa chỉ nguồn không có giá trị. Guest DHCP/DNS hoạt động; có deny counter IPv4/IPv6 tăng. [Transcript](../tests/evidence/security/T08_HN_2026-12-21_084421.txt).
- Bắt DHCP: SRV01 nhận DISCOVER và phát OFFER qua hai relay, nhưng capture dây IoT chỉ có DISCOVER. ACC01 giữ binding PC10 `.21`/PC20 `.22`, còn client lúc đầu dùng `.22`/`.24`; có DAI DHCP Drops. Renew riêng PC10 về `.21` giúp ping SRV01 10/10, chưa chứng minh toàn bộ đường Corporate đã tốt.
- Sửa policy M4-004/M4-006 và generator: cho DHCP reply UDP67 từ đúng SRV01/SRV02 tới relay `.2/.3` và UDP68 tới client của đúng zone. Đây là trường hợp ECMP có thể đưa reply qua DIST ngang hàng; nguyên nhân thực tế vẫn cần xác nhận bằng retest/counter. Đã sinh lại sáu file DIST và kiểm tra offline. Công cụ T08 không còn tính deny IPv4 là đạt khi client chưa có IPv4.
- Bổ sung nguồn NTP/Syslog Vlan99 trên switch, Loopback0 trên EDGE đang chạy; giữ hai endpoint `.11/.12`, lưu cấu hình. Phạm vi: HQ-DIST01, HQ-ACC01, HQ-EDGE01 và HN-DIST01/02, HN-ACC01/02, HN-EDGE01. SRV01 nhận NTP từ8 địa chỉ thiết bị và Syslog marker mới từ7 thiết bị; marker HQ-DIST01 đầu phiên chưa thấy ở server. [Evidence server và từng node](../tests/evidence/services/T04_NTP_Syslog_2026-12-21/). **NTP có traffic nhưng chưa đạt đồng bộ**: HN-DIST01 còn SPIK, không có selected peer; SRV01 dùng local stratum10 trong lab cô lập.

## Chỗ dừng cần chú ý

**ACL DHCP reply mới chưa được nghiệm thu hoặc write memory.** HN-DIST01 đã nạp đủ bốn zone, có [output sau nạp](../tests/evidence/security/TVI-HN-DIST01_DHCP_peer_ACL_2026-12-21.txt). HN-DIST02 đang ở bước VOICE thì owner yêu cầu chốt phiên; tiến trình đã ngắt và đóng SSH. GUEST/IOT đã qua bước gửi lệnh; VOICE có thể đã nhận một phần hoặc toàn bộ batch; CORP chưa bắt đầu. Phải đọc running-config hai DIST trước khi tiếp tục, không mặc định cả hai khớp nhau. Không xóa ACL hoặc tắt snooping/DAI để làm test đạt. HQ/DN chưa nạp sửa đổi này.

HN-ACC01 còn **SSH Disabled / không có SECSH key**; đã lưu metadata, không tạo lại RSA trong phiên này. Dùng console cho node này; không thay đổi snapshot nghiệm thu T14 cũ.

## Còn thiếu theo yêu cầu

1. T10: xác định drop/độ trễ trên đường mô phỏng, có baseline sạch rồi đo lại FIFO/LLQ; kiểm tra/nạp các EDGE WAN còn thiếu (đặc biệt EDGE02). Chưa thể suy ra mọi WAN đã có QoS từ hai EDGE01 đã kiểm tra.
2. T08: hoàn tất và retest sửa đổi DHCP trên cả hai DIST HN, đối chiếu binding/lease, thử lại Corporate/IoT; hoàn thành Management/same-VLAN VTY và Internet allow/deny. Chưa chạy full DN trong phiên này. Timeout đơn lẻ không được tính là ACL PASS.
3. NTP/Syslog: xử lý clock offset và xác nhận selected peer; hoàn thành các thiết bị HQ còn lại, DN, SRV02 và log nhận ở server thứ hai. Không coi cấu hình endpoint là chứng minh dịch vụ đầy đủ.
4. Host/DC: giữ dây DC và chia module theo RAM; chưa đo peak DC hoặc boot thử bốn vEOS trong phiên này. Evidence F7/F8 hai leaf trước đây vẫn giữ nguyên, không suy ra full fabric PASS.
5. Export tích hợp cuối: chờ cấu hình và nghiệm thu của các thành viên xong. Chỉ có checkpoint trước thay đổi; chưa có archive cuối hoặc T14 mới.

## Host lúc chốt

GNS3 `TVI-Final-Integrated` vẫn mở. Đang bật: MGMT-CLOUD; HQ-DIST01/ACC01/EDGE01/SRV01; HN-DIST01/02, ACC01/02, EDGE01, PC10/PC20/PC40/IOT50; ISP-A. Các probe QoS, DN, DC và SRV02 đang tắt. Không xóa project cũ.

Mẫu cuối cgroup khoảng5.50 GiB; `MemoryHigh=5.5 GiB`, `MemoryMax=6 GiB`, CPUQuota800% runtime, swap cap1 GiB. `oom=0`, `oom_kill=0`, nhưng đã chạm high nên không bật thêm DC cùng cụm này. Reboot có thể làm mất override runtime. CPU800% chỉ dùng sau ba lượt A/B/C; không trộn điều kiện đó vào bảng đo CPU600%.

Checkpoint riêng `lab/runtime/m4-t10-20261221/before-T10-private.gns3project`:231179841 bytes, SHA-256 `1009ed2701d27caa9fdc68e4dbc837c16c779579ff3974de3069d21e6cec0f7a`. Archive, image, raw cấu hình chứa secret và script vận hành riêng không đưa lên Git. Checkpoint này chưa chứa thay đổi của phiên.
