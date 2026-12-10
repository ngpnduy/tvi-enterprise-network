# Kiểm thử

T01–T16 theo phân công; trạng thái thực tế trong `test-matrix.csv` và evidence từng owner. Không thay kết quả campus/automation bằng canary. T16 là review thiết kế.

- `NOT_RUN`: chưa chạy; `BLOCKED`: còn dependency.
- `PASS` / `FAIL`: kết quả thật có evidence.
- `NOT_IMPLEMENTED`: không triển khai theo giới hạn được ghi rõ, không tính PASS.

Owner lưu proof theo module; Người 5 tổng hợp. Raw config/log có credential không vào Git. M4-Hxx tách bàn giao host/tài liệu khỏi nghiệm thu dịch vụ/protocol.

## Kiểm tra Người 4

```sh
python -m unittest discover -s lab -p test_validate_member4.py -v
python lab/validate_member4.py
python lab/validate_member4.py --require-ready
```

Validator đọc IP host có CIDR hoặc IP trần kèm subnet canonical. Baseline DRAFT dùng được allocation canonical DRAFT; baseline approved yêu cầu allocation APPROVED. Unknown endpoint, CIDR/gateway sai, địa chỉ trùng, AAA bật sớm và PASS thiếu proof bị chặn. Không sửa trạng thái thiết kế để làm test qua.

- [Validation](results/member4-validation.json): PASS cấu trúc không đồng nghĩa READY.
- [Acceptance](results/member4-acceptance.json): owner/timestamp/proof và review/runtime gates.
- [IOSv template](evidence/host/iosv-template-check-2026-12-10.json), [boot](evidence/host/wan-host-readiness-2026-12-10.json), [Linux](evidence/host/services-host-readiness-2026-12-10.json), [DC thiếu RAM](evidence/host/dc-2leaf-host-readiness-2026-12-10.json).
- [Host sau restore](evidence/host/host-restored-2026-12-10.json), [môi trường](../lab/environment.md).

Exit 0: cấu trúc hợp lệ; exit 1: dữ liệu lỗi. `--require-ready` trả exit 2 khi còn blocker. Validator không dùng preflight quá 24 giờ hoặc thiếu dữ liệu để tuyên bố capacity mới; 30 GiB là ngân sách ban đầu cho full lab.
