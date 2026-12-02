# Automation — Người 5

Python + Netmiko + PyYAML, chạy trực tiếp trên macOS của Người 5 trong venv. Người 4 quản lý host Windows/GNS3 VM; chỉ chạy test thiết bị sau khi xác nhận đường SSH từ Mac tới management IP. Đây là scaffold, chưa có logic kết nối/provision/backup; `auto_provision.py` chủ động dừng với exit code 2 để không báo thành công giả.

## Chuẩn bị môi trường

Chạy từ thư mục gốc dự án:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r automation/requirements.txt
```

Sau khi test trên môi trường nhóm, ghi/pin phiên bản dependency đã kiểm chứng. Hiện chưa cài hay khóa phiên bản.

- `inventory.yaml`: nguồn thiết bị duy nhất; điền IP quản trị thực sau khi IP plan được khóa.
- `payloads/baseline.yaml`: Người 4 cung cấp NTP/Syslog/banner/AAA; hiện là draft, AAA chưa được phép đẩy.
- `payloads/vlans.yaml`: VLAN chuẩn, Người 5 xử lý theo site/role, không provision VLAN lên ISP/router.
- `.env.example`: tên biến môi trường tham khảo, không chứa secret. Code tương lai dùng `os.environ` hoặc `getpass`; không tự nạp `.env` nếu chưa hiện thực.
- `src/`: module Python sẽ được Người 5 bổ sung; `tests/`: test logic/error handling khi có implementation.
- `backups/`, `logs/`: output runtime không commit mặc định. Chép evidence đã lọc secret sang `tests/evidence/automation/` khi cần.

Yêu cầu chi tiết và luồng trước–sau ở phần 7 của `../task_assignment.md`.
