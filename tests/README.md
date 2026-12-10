# Kiểm thử

T01–T16 trong `test-matrix.csv` được tạo từ phần 8 của kế hoạch và vẫn NOT_RUN. Các dòng M4-Hxx tách kiểm tra tài liệu/host bàn giao Người 4: PASS cấu trúc tài liệu không có nghĩa lab hoặc dịch vụ đã đạt.

- `NOT_RUN`: chưa thực hiện.
- `PASS` / `FAIL`: kết quả test thực tế, phải có evidence.
- `BLOCKED`: thiếu đầu vào; ghi nguyên nhân.
- `NOT_IMPLEMENTED`: không triển khai theo giới hạn được ghi rõ; không tính là PASS.
- T16 là review thiết kế, không phải test tính năng trên thiết bị.

Evidence theo `evidence/<module>/Txx_<description>_<date>`; có thể dùng `.txt`, `.png`, `.pcap` đã kiểm tra thông tin nhạy cảm. `results/` lưu tổng hợp các lượt chạy. Người phụ trách tự điền kết quả, Người 5 tổng hợp.

## Bàn giao Người 4

- `results/member4-validation.json`: kết quả `python lab/validate_member4.py`; kiểm tra CSV/YAML và báo riêng readiness.
- `results/member4-acceptance.json`: review và runtime gates; PASS phải có timestamp kèm file evidence thật. Chưa có review/live test nào PASS.
- `evidence/host/host-preflight-2026-12-03.json`: snapshot mới nhất, sau dọn package/xóa hai VM đã được owner duyệt và thử local canary; full-lab storage gate còn BLOCKED. Snapshot 02/12 là lịch sử.
- `evidence/host/gns3-canary-2026-12-03.json`: API/console local, hai VPCS và export/reimport PASS trong phạm vi canary; KVM FAIL. Tailscale đã cài nhưng NeedsLogin. Không thay các acceptance gate switch/remote/Mac SSH bằng kết quả VPCS.
- `evidence/host/old-vm-removal-2026-12-03.json`: xóa hai VM cũ theo xác nhận rõ của owner, bao gồm guest data; dữ liệu ngoài đúng hai thư mục được giữ.
- Mỗi lần đo tiếp theo lưu `host-preflight-YYYY-MM-DD.json` theo ngày Việt Nam. Validator đọc tên ngày mới nhất, không dùng kết quả cũ nếu file mới lỗi, và chặn snapshot quá 24 giờ hoặc timestamp tương lai quá 5 phút.
- `python -m unittest discover -s lab -p test_validate_member4.py -v`: kiểm tra chống báo ready sai, endpoint chưa duyệt, AAA chưa có recovery proof và PASS thiếu evidence.
- `python lab/validate_member4.py --require-ready`: exit 2 khi còn blocker; exit 1 khi file không hợp lệ; exit 0 chỉ khi các gate bắt buộc đã đạt. Không gọi script này là acceptance test của service runtime.
