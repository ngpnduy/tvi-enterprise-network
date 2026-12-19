# Người 5 · Bàn giao ngày 19/12/2026

**T14 bổ sung từ N4:** [biên bản và checksum](t14-export-import-evidence-2026-12-19.md) đã có 12 cặp startup hash cho bản post-T12 được Mac kiểm tra 12/12. Bản mới chứa T09 là `N2-T14-post-T12-T09-20261219-2002`, đang đóng; còn recheck ACC thay đổi và owner sign-off. Manifest chỉ ra bốn ACC HQ/DN cũng đổi cấu hình ngoài hai ACC HN, nên không chỉ xét hai switch HN khi chốt phạm vi cuối.

Đối chiếu [phân công, mục 4 và 7](../task_assignment.md) với [hướng dẫn chạy](../automation/README.md) và [báo cáo tiếng Anh](report-info/N5_automation_EN.md).

| Mục | Đã kiểm chứng | Phần còn thiếu |
|---|---|---|
| N5.1 | [SSH và Netmiko từ Mac tới 12 switch](../tests/evidence/automation/Campus_backup_2026-12-12.md), inventory và test matrix | EDGE, ISP và EOS chưa thuộc inventory thực tế. Xác nhận với owner thiết bị nào đã có SSH và được phép backup |
| N5.2 | [Canary HQ-DIST01](../tests/evidence/automation/M3_HQ_canary.md), đọc trước/sau, kiểm tra và lưu | N4 review payload cuối, AAA giữ tắt |
| N5.3 | [T12](../tests/evidence/automation/T12_2026-12-19.md) đạt 12/12, chạy lại 0 lệnh | Tạo/đổi tên VLAN và đọc EOS mới kiểm thử mô phỏng. N2 đối chiếu tác động VLAN |
| N5.4 | [T13](../tests/evidence/automation/T13_batch_2026-12-12.md) tiếp tục sau timeout. Log công khai đã lọc | Lỗi xác thực được mô phỏng. Không có bằng chứng thử sai mật khẩu trực tiếp. N2 xác nhận lượt chạy độc lập. Trước VTY ACL, N5 và N4 đối chiếu IP nguồn thực tế bằng show users trong phiên SSH |
| N5.5 | [Ma trận](../tests/test-matrix.csv) đủ 16 mã. Có bằng chứng reload và nhập bản cũ | [T14](../tests/procedures/N5_T14.md) đã [xác thực Mac trên 12/12 switch](../tests/evidence/automation/T14_post_T12.md) sau T12, biên bản export/startup đã bổ sung; còn recheck snapshot T09 mới, xác nhận owner và đóng gói |

## Điều phối nghiệm thu

Ngày 19/12 có 6 PASS, 1 FAIL, 1 BLOCKED và 8 NOT_RUN. Các hàng M4-H được tính riêng. Chạy lại khi nhận cập nhật bằng `.venv/bin/python automation/acceptance.py`. Kiểm tra nội dung proof trước khi đổi trạng thái.

| Owner | Việc cần chốt |
|---|---|
| N1 | T01 địa chỉ và dung lượng. Cùng N3 xác nhận phạm vi T11 |
| N2 | Giữ T03 FAIL theo D11, ghi giới hạn chuyển tiếp IPv6. T09 chỉ trong phạm vi có evidence. Kiểm tra lại switch sau restore |
| N3 | T06 BGP/IPsec, T07 failover với N4, T11 EVPN theo tài nguyên thực tế, phần WAN của T16 |
| N4 | T08 ACL, T10 QoS, T15 dịch vụ dự phòng. Cùng N3 và reviewer hoàn tất T16. Đã xuất lại sau T09 Hà Nội và bổ sung biên bản import/startup. N2 và N5 kiểm tra các ACC thay đổi trên snapshot mới theo manifest |
| N5 | Gắn run ID và xác nhận từng owner vào biên bản T14. Cập nhật trạng thái, tổng hợp báo cáo, rà soát gói nộp |

## Cập nhật Step 9 sau bản 20:02

[Bảng đối chiếu mới nhất](N5-Step9-review.md) thay thế các việc chờ kiểm tra ACC nêu ở phần trên. Đã đối chiếu 6 ACC qua ba site. Xem [kết quả và ngoại lệ](../tests/evidence/automation/T14_DN_post_T09_2026-12-19.md). N2 và N4 còn cần chốt PC20, trạng thái khóa và nghiệm thu.

## Trước khi đóng gói

- Ghi commit cuối và SHA-256 bản export tương ứng. Gắn bằng chứng thực tế theo từng test, giữ cả kết quả lỗi và giới hạn. Thu phần báo cáo từ từng owner.
- Chạy bộ offline và kiểm tra liên kết theo README automation. Nếu dùng `--require-pass`, mã thoát 1 cho biết còn test chưa đạt.
- Kiểm tra danh sách tệp gửi. Chỉ chia sẻ cấu hình đã lọc và hướng dẫn cấp lại thông tin bí mật. Loại .venv, log thô, thư mục backup, khóa, cấu hình rendered và archive riêng khỏi Git. N4 bàn giao bản lab qua kênh được nhóm kiểm soát.
