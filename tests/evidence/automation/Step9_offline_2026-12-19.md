# Step 9 · Offline · 19/12/2026

Kiểm tra trên nhánh feat/n5-step9-completion từ adf202f, không mở kết nối thiết bị. Không thay đổi kết quả T12–T14.

| Lệnh từ gốc repo | Kết quả |
|---|---|
| PYTHONPATH=automation .venv/bin/python -m unittest discover -s automation/tests | 31/31 |
| .venv/bin/python -m unittest discover -s tests/offline | 9/9 |
| .venv/bin/python -m unittest discover -s lab -p 'test_validate_member4.py' | 17/17 |
| .venv/bin/python automation/acceptance.py | Không thiếu ID hay đường dẫn bằng chứng mà script kiểm tra |
| .venv/bin/python automation/auto_provision.py --offline --all | 20261219T120213_306922Z, 12 thành công, 0 lỗi, 0 bỏ qua, 14 sự kiện gồm bắt đầu và kết thúc |

9 bản startup cũ đề xuất tổng 45 lệnh baseline. Không suy ra drift trên lab từ số này. Inventory thiết kế cho 24 ứng viên, chỉ 12 switch campus đủ điều kiện ghi. Kiểm thử dùng phiên SSH giả lập cho luồng tạo VLAN 10/20/30/99, VLAN thử 998, chặn xung đột, AAA cục bộ, kiểm tra đăng nhập mới, lỗi xác thực, kiểm tra lại không đổi, backup đa nền tảng và lỗi trước/sau thao tác. Log dùng loại ngoại lệ và không chứa chuỗi bí mật thử nghiệm.

Còn cần [thử trực tiếp](../../procedures/N5_Step9.md) AAA, tạo VLAN và chụp trên inventory đã xác nhận. Kết quả offline không xác nhận hỗ trợ lệnh trên từng image, khả năng truy cập EDGE/ISP/EOS hoặc tính bền vững sau reload.

## Rà soát sau ba lượt T14 ngày 19/12

Cùng ba lệnh unittest phía trên đạt **36 automation + 9 tests/offline + 17 validator = 62/62** trên nhánh hiện tại và trên cây thử ghép với origin/main 6dfcf44 trong thư mục tạm. Chưa merge Git. Các bài mới kiểm tra trạng thái VLAN lạ, thu lại trạng thái khi lỗi ghi, thiếu file hoặc sai chuỗi log, cấu trúc thư mục đề và giải nén gói Automation để chạy offline 12 switch. Dùng môi trường Python hiện có, chưa thử cài phụ thuộc trên host mới.

- Nhánh N5, run 20261219T164543_969070Z, 12/12 đọc được, 45 lệnh dự kiến.
- Cây ghép thử, run 20261219T164545_638924Z, 12/12 đọc được, 25 lệnh dự kiến. Khác biệt do 4 startup ACC HQ/DN được cập nhật trên main. Không dùng các lượt này để cấp quyền ghi.
- check_fleet.py --unchanged đối chiếu [ba lượt PLAN_ONLY thật](T14_DN_post_T09_2026-12-19.md) với inventory từng site, summary, file backup và log. Mỗi site 4 đích, 10 sự kiện, 0 lệnh. HN có can thiệp RSA trước khi chạy đủ 4 đích.
- acceptance.py không thiếu ID hoặc evidence theo điều kiện của script. --require-pass trả 1 vì T03 FAIL, T14 BLOCKED và tám hàng NOT_RUN.
- Đã thử giải nén gói Automation, kiểm tra CRC và chạy offline với 12 startup lưu riêng. Chỉ phát hành thành phần Automation sau khi rà lại chính sách và code cuối.
