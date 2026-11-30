# Kiểm thử

`test-matrix.csv` được tạo từ phần 8 của kế hoạch; mọi dòng đều NOT_RUN, chưa có bằng chứng thực nghiệm.

- `NOT_RUN`: chưa thực hiện.
- `PASS` / `FAIL`: kết quả test thực tế, phải có evidence.
- `BLOCKED`: thiếu đầu vào; ghi nguyên nhân.
- `NOT_IMPLEMENTED`: không triển khai theo giới hạn được ghi rõ; không tính là PASS.
- T16 là review thiết kế, không phải test tính năng trên thiết bị.

Evidence theo `evidence/<module>/Txx_<description>_<date>`; có thể dùng `.txt`, `.png`, `.pcap` đã kiểm tra thông tin nhạy cảm. `results/` lưu tổng hợp các lượt chạy. Người phụ trách tự điền kết quả, Người 5 tổng hợp.
