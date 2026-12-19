# Người 5 · Đối chiếu Step 9 ngày 19/12/2026

Nguồn là đề Assignment 2, tính từ trang đầu PDF. Tr. 4 dành 1 điểm cho automation. Tr. 9 yêu cầu đồng thời inventory, provision và backup. Tr. 15 chia tiêu chí riêng của Step 9 thành 50% thực thi, 30% xử lý lỗi và chạy lại, 20% chất lượng và bảo mật. Không dùng tỷ lệ số switch để suy ra điểm.

| Yêu cầu | Bằng chứng | Còn thiếu |
|---|---|---|
| Inventory và đăng nhập, tr. 9, 24 | [Inventory](../automation/inventory.yaml) có 12 switch, thông tin xác thực lấy từ môi trường hoặc getpass. Kiểm tra host key bắt buộc. | N3/N4 xác nhận danh sách router, ISP và EOS thực sự chạy cùng địa chỉ quản trị. 24 ứng viên thiết kế không đồng nghĩa 24 phiên SSH. |
| Control node, tr. 18–19 | Mac qua đường quản trị tới VLAN 99, đã thấy AUTO01 tại 10.10.1.20. | N4 xác nhận loại node Linux/container trong lab, nơi thực thi, phiên bản và khả năng tới từng IP quản trị. Nếu chỉ chạy từ Mac qua cloud, ghi rõ khác biệt với yêu cầu chạy từ host trong lab. |
| Baseline, tr. 9 | [T12](../tests/evidence/automation/T12_2026-12-19.md) ghi 55 lệnh trên 11 switch, một switch đã đúng. Cả 12 chạy lại 0 lệnh. | [AAA local](../tests/evidence/automation/Step9_AAA_HQ_2026-12-20.md) đã thử trên HQ-ACC02, phiên SSH mới đạt quyền 15, lưu thủ công. Còn thử nhánh tự lưu trên bản sạch và xác nhận phạm vi DIST với N4. Chưa chứng minh accounting hay AAA toàn campus. |
| VLAN theo payload | 10 Executive → EXEC_FINANCE, 20 Engineering → RND_ENGINEERING, 30 Logistics → LOGISTICS_OPS, 99 Management → MANAGEMENT. [Payload](../automation/payloads/vlans.yaml) giữ tên của thiết kế nhóm. Mô phỏng đủ bốn ID. | Bốn VLAN có sẵn trên lab. [VLAN 998](../tests/evidence/automation/Step9_VLAN_HQ_2026-12-20.md) đã tạo và lưu tự động trên HQ-ACC02, chạy lại 0 lệnh. Không xóa VLAN 99 đang quản trị. |
| Backup, tr. 9 | [T13](../tests/evidence/automation/T13_batch_2026-12-12.md) và [ba lượt sau T09](../tests/evidence/automation/T14_DN_post_T09_2026-12-19.md). Đã có lệnh lấy running và interface brief trước/sau. | Đã chụp trước và sau trên 4 switch HQ, gồm 3 switch chỉ đọc. Chưa bao phủ router và DC. Ba preview theo site chỉ có fleet_before. |
| Lỗi và chạy lại, tr. 15, 24 | T13 có timeout thật rồi thiết bị tiếp theo thành công. [Offline](../tests/evidence/automation/Step9_offline_2026-12-19.md) có lỗi xác thực, lỗi CLI, không lưu khi verify thất bại. | Hai profile đã chạy lại 0 lệnh. Giữ lượt lỗi timeout và lỗi so sánh AAA trong biên bản. Lỗi fleet_before chặn ghi toàn lượt, lỗi từng đích được ghi riêng. |
| Demo, báo cáo và nộp, tr. 5, 7–8, 24–25 | [Tư liệu tiếng Anh](report-info/N5_automation_EN.md), [hướng dẫn gói](../automation/SUBMISSION.md). | N2 chạy độc lập. Nhóm rà soát nguồn và trích dẫn, chụp ảnh có ngữ cảnh, diễn tập trong 15 phút chung. Đóng gói lại sau lần chỉnh cuối. |

## Thứ tự thực hiện

1. Nếu cần chứng minh tự lưu AAA, dùng bản sao sạch và [quy trình Step 9](../tests/procedures/N5_Step9.md) với bản sửa ngày 20/12. Không xóa AAA trên bản đã kiểm chứng để ép chạy lại.
2. N3/N4 xác nhận phạm vi thiết bị hạ tầng và host điều khiển. Chỉ thêm endpoint đã kiểm tra vào inventory. Nếu không đủ tài nguyên, chia đợt, liệt kê thiết bị thiếu và không tuyên bố đã chụp đồng thời toàn mạng.
3. N2 xác nhận cách xử lý MAC của PC20 với DAI, N4 xác nhận SSH sau lưu và khởi động trên bản thử. T14 còn BLOCKED đến khi có bằng chứng phù hợp và owner xác nhận. Giữ kết quả lỗi ban đầu.
4. Khi demo ngắn, dùng preview có giới hạn trên HQ để trình diễn đọc trạng thái và log. Chuẩn bị bằng chứng ghi và chạy lại trước buổi demo. Lượt DN chỉ đọc đã mất hơn 9 phút nên không dựa vào chạy cả ba site trong buổi 15 phút.
