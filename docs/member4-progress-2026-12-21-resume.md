# Member 4 — tiếp tục phần còn lại, 21/12/2026 UTC

**Đang triển khai; chưa nghiệm thu toàn bộ.** Pull tới `c71492a`, giữ thay đổi RSA/HTTP-off/T09 của Người 2 và project N1-DC-underlay. Không xóa các project cũ. Bổ sung cho [phiên trước](member4-session-2026-12-21.md).

| Hạng mục | Đã kiểm tra | Còn lại / blocker |
|---|---|---|
| T10 | Đủ A/B/C ở bản sao7 VM, DSCP EF46/AF31=26/data0. Lượt giảm tải: voice loss A0%, FIFO72%, LLQ0%; jitter LLQ238.763ms | **Chưa đạt T10 đầy đủ.** Tải chỉ1/10, shaper danh nghĩa1Mbps, delay/jitter cao. Lượt2Mbps/tải đầy đủ trước vẫn FAIL; không gộp điều kiện đo khác nhau |
| T08 HN nội bộ | **20/20** bước đúng mong đợi; bốn lease thật, Guest/IoT DNS được, deny IPv4/IPv6 tăng; Corporate liên lạc được. Binding ACC01/02 khớp cả bốn IP/MAC | Internet đang chuẩn bị; không suy ra toàn bộ T08 PASS |
| T08 HN quản trị | SSH IPv4 vào hai DIST, privilege15; same-VLAN VTY IPv4 deny0→5, VTY IPv6 deny0→7. Ping quản trị đến Guest/IoT5/5 từ mỗi DIST | SSH IPv6 từ host đến hai DIST timeout, cần kiểm tra đường IPv6; không coi đây là ACL âm PASS |
| T08 DN | Giữ cấu hình/evidence LAN của Người 2 | Chưa chạy full DN trong phần đã chốt của phiên này |
| NTP/Syslog | SRV01 chrony/rsyslog active, listener IPv4/IPv6 đúng cổng. NTP IPv4 trả lời stratum10, Syslog IPv4 có marker nhận thật; marker HQ-ACC01/EDGE01 và HN-ACC01/ACC02/EDGE01 đã tới SRV01 | IPv6 host→SRV01 timeout. Cisco có phản hồi NTP nhưng chưa chọn peer: HN-EDGE01 reach377,21 gói nhận/23 gói gửi, jitter118961.62ms, peer “insane, invalid”. Không báo đồng bộ thành công |
| WAN QoS | Khôi phục/lưu intended LLQ2Mbps trên HQ/HN EDGE01; generator thêm voice burst50000 byte để chịu batching VM | Các EDGE còn lại cần kiểm tra/nạp/lưu; file generator không phải runtime PASS |
| Host/DC | Final50 node/79 link, giữ bốn dây quản trị DC tại HQ-ACC02 và bản sao QoS đã lưu/dừng/đóng | Chạy DC riêng; F7/F8 hai leaf cũ không chứng minh full4-vEOS PASS |
| Export | Có checkpoint nguồn trước thay đổi và SHA-256 | Bản cuối chờ các thành viên hoàn tất; chưa có final/T14 mới |

## Evidence

- [T10 hiệu chỉnh riêng](../tests/evidence/qos/T10_calibrated_2026-12-21/README.md), [lượt tải đầy đủ thất bại](../tests/evidence/qos/T10_2026-12-21.md). Tool có `--rate-scale`/`--drain-seconds`; synthetic5pps không phải G.71150pps.
- [HN nội bộ](../tests/evidence/security/T08_HN_2026-12-21_171628.txt), [binding](../tests/evidence/security/T08_HN_bindings_resume_2026-12-21.txt), [VTY/SSH/diagnostic](../tests/evidence/security/T08_HN_management_resume_2026-12-21.txt).
- [Dịch vụ SRV01](../tests/evidence/services/NTP_Syslog_resume_2026-12-21/TVI-HQ-SRV01-services.txt), [gói thật từ host](../tests/evidence/services/NTP_Syslog_resume_2026-12-21/TVI-HQ-SRV01-actual-traffic.json), [marker tại server](../tests/evidence/services/NTP_Syslog_resume_2026-12-21/TVI-HQ-SRV01-device-traffic.txt), [NTP chi tiết](../tests/evidence/services/NTP_Syslog_resume_2026-12-21/TVI-HN-EDGE01-ntp-diagnostic.txt).

ACE DHCP peer-DIST theo M4-004/006 chỉ cho đúng server/relay/cổng; giữ deny, không mở permit-any. HN-DIST01/02 đã lưu sau lượt nội bộ. Lease quan sát: PC10 `10.20.14.22`, PC20 `10.20.8.22`, Guest `10.20.12.23`, IoT `10.20.64.22`; không phải IP tĩnh mới.

## Bảo toàn và tài nguyên

Checkpoint `lab/runtime/m4-resume-20261221/before-resume-private.gns3project`: **254109709 bytes**, SHA-256 `ddee1ab74181455650cce381bcce96cb4441aee010f66c86365fcb9b578ae49e`. Archive/image/raw config/credential giữ riêng, Git bỏ qua.

Lượt T10 riêng dùng CPUQuota800%, MemoryMax6GiB, MemoryHigh5.5GiB. Với HN10 QEMU, cgroup chạm high, Windows còn khoảng1.76GiB trống; mẫu kiểm tra không có OOM/OOM-kill. Sau đó chỉnh **runtime** CPUQuota1000%, MemoryHigh5.85GiB, vẫn MemoryMax6GiB/swap cap1GiB; không bật thêm VM. Có CPUHOG và prompt bị syslog chia cắt; chưa đủ cơ sở quy tất cả lỗi cho RAM hoặc một nguyên nhân duy nhất.

Thêm route riêng `10.10.2.0/25` qua `10.10.1.1 dev tvi-mgmt0 src10.10.1.20` để truy vấn server không đi gateway ngoài lab. Không quảng bá corporate/server ra tailnet. Override/route runtime có thể mất sau reboot.

## Kiểm tra code

Chạy `python3 -m unittest discover -s tests/offline -v` bằng Ubuntu WSL: **39/39 OK**. Bộ test cần bash/quyền POSIX và TOS metadata Unix; chạy trực tiếp trên Windows không tương đương. Test code không thay nghiệm thu T08/T10/T14.
