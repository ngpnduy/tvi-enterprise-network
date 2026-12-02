# Lab

- `projects/`: thư mục làm việc GNS3 cục bộ, mặc định không commit dữ liệu sinh ra.
- `exports/`: file topology/export nhẹ đã kiểm tra, không kèm vendor image.
- `modules/wan/`, `modules/dc/`: topology thử riêng của Người 3; không ảnh hưởng bản tích hợp.
- `environment.md`: phiên bản, tài nguyên, kết quả khả thi thực tế do Người 2 ghi và bàn giao cho Người 5.

Chưa có file `.gns3` chạy được. Chỉ đưa export đã thử vào repo; không tạo topology giả để đánh dấu hoàn thành.

Người 2 chịu trách nhiệm cài VMware/GNS3 VM, image, bật/tắt host, snapshot/export và đường truy cập. Người 5 phụ trách Python/Netmiko, inventory và test matrix; không cần có máy Windows ở cạnh.
