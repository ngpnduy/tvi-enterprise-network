# T10 — lượt hiệu chỉnh tách riêng ngày 21/12

**Có bằng chứng ưu tiên voice; chưa đạt toàn bộ T10/SLA thoại.** Không thay thế lượt tải đầy đủ đã thất bại trong `../T10_2026-12-21.md`.

Project thử `M4-QoS-Isolated-20261221` là bản sao checkpoint của Final, chỉ chạy 7 QEMU: ISP-A, hai EDGE01, hai DIST01 và hai probe. Probe nối trực tiếp VLAN60 tại DIST trong bản sao. Topology Final không bị đổi dây. Host CPUQuota800%, RAMMax6GiB, MemoryHigh5.5GiB. Lượt này diễn ra trước lần tăng quota phục vụ kiểm tra ACL.

Mỗi lượt phát 30 giây, chờ drain20 giây. Tải bằng **1/10** cấu hình gốc: ba luồng synthetic voice 5pps ×160 byte UDP, video6.2pps ×1200 byte và data31.2pps ×1200 byte. Đây không phải ba cuộc gọi G.71150pps. Shaper danh nghĩa IOS1Mbps; LLQ voice20%/burst25000 byte, video35%, control5%. A không có data; B và C phát cùng cả ba loại. Sender không đặt DSCP, receiver đọc DSCP từ gói thực tế. Không thay đổi bảo vệ IPsec.

| Chỉ số nhận | A: LLQ, voice/video | B: FIFO + data | C: LLQ + data |
|---|---:|---:|---:|
| Voice loss | 0% | 72% | 0% |
| Voice jitter trung bình ba luồng | 242.333ms | 839.797ms | 238.763ms |
| Voice extra-delay P95 trung bình ba luồng | 4481.833ms | 11103.133ms | 7410.500ms |
| Voice UDP payload throughput tổng | 0.019259Mbps | 0.005904Mbps | 0.019317Mbps |
| Video loss | 0% | 69.355% | 49.462% |
| Video jitter | 197.280ms | 666.290ms | 203.970ms |
| Video UDP payload throughput | 0.059537Mbps | 0.020017Mbps | 0.030520Mbps |
| Data loss | — | 70.406% | 73.504% |
| Data UDP payload throughput | — | 0.097018Mbps | 0.078377Mbps |

Nhận DSCP EF46, AF31=26 và data0. A nhận đủ450/450 gói voice và186/186 video; C nhận đủ450/450 voice. LLQ giảm mất gói voice so với FIFO trong điều kiện thử này, nhưng độ trễ/jitter vẫn rất cao, kể cả A. Shaper danh nghĩa1Mbps không chứng minh đường mô phỏng đạt throughput1Mbps. Chưa xác định duy nhất nguyên nhân nằm ở lịch CPU, timing IOSv hay đường WAN mô phỏng.

Extra-delay là độ tăng so với độ lệch đồng hồ thấp nhất của từng luồng, không phải phép đo độ trễ một chiều với hai đồng hồ được đồng bộ. Throughput tính theo payload UDP/cửa sổ nhận thực tế, gồm backlog, không phải offered rate. Không so trực tiếp số đo này với lượt 2Mbps trên topology đầy đủ.

Đã khôi phục policy dự kiến2Mbps/voice burst50000 byte sau lượt thử, xóa policy tạm, lưu/dừng bản sao. Các file before/after, sender, [receiver](receiver.jsonl) và [comparison](comparison.json) được giữ riêng. Tool SHA-256 `961cdfcd2cce69af6bc619874a3a19e5a008401849303b42552fc43b045f6e31`.
