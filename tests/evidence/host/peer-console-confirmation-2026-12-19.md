# M4-H05 — đối chiếu xác nhận console của Người 2

Ghi nhận ngày 19/12/2026, **bằng chứng lịch sử, không phải một lượt remote test mới hôm nay**.

Người dùng chuyển ảnh tin nhắn của Người 2: Người 2 cho biết đã vào project/console trên host trong những ngày trước, việc còn lại là ghi nhận vào repo. Ảnh không nêu thời điểm thao tác hoặc source Tailscale IP; không tự điền các thông tin đó.

Đối chiếu với evidence do Người 2 ghi trong repo:

- [T09 ngày 14/12](../lan/T09_ACC01_2026-12-14.md) xác định project `N2-dev`, VLAN 10 và ACC01 tại HQ/HN/DN.
- [HQ console](../lan/hq/t09_before.txt): header 14/12/2026 12:51:15, `100.119.42.5:5015`, hostname `TVI-HQ-ACC01` và output `show clock`.
- [HN console](../lan/hanoi/t09_before.txt): 14/12/2026 13:01:32, `100.119.42.5:5029`, output switch thật.
- [DN console](../lan/danang/t09_before.txt): 14/12/2026 14:30:57, `100.119.42.5:5043`, output switch thật.

Theo lời xác nhận peer trong ảnh kết hợp các transcript này, **M4-H05 PASS cho việc peer đã truy cập project và console**. Đây là reconciliation của kết quả đã làm, không chuyển host self-test thành Mac test mới và không xác nhận mọi endpoint hiện đang bật.

Ảnh nguồn giữ private trong `lab/runtime/l2-acceptance-2026-12-19/peer-statement-source-private.png`; SHA-256 `4eef04f4e5cb0e3f2cd5a792c96568c32846c2b14173852d6141acd16a97eced`. Không đưa chat screenshot/credentials vào Git.

**Phần B05 còn lại:** review quyền team và route policy của tailnet. [Host-side review](host-access-review-2026-12-19.json) xác nhận API authenticated, host input filter và chỉ advertise ba management /25 theo D18; không thay review identity/ACL của tailnet admin. M4-B05 chưa đóng hoàn toàn.

Sau đổi mạng/reboot hoặc khi cần lượt xác nhận mới, dùng `lab/scripts/verify_remote_console.py` từ máy peer theo [quy trình](../../procedures/M4_l2_recovery.md). SSH/Netmiko sau restore là gate riêng.
