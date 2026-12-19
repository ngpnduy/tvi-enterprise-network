# Step 9 · Tạo VLAN trên N5-Step9-Demo

Ngày 20/12/2026 giờ Việt Nam, mã lượt dùng UTC. Inventory hq-step9.yaml gồm TVI-HQ-DIST01/02 và TVI-HQ-ACC01/02. Chỉ TVI-HQ-ACC02 được chọn ghi. Console trước thử cho thấy VTP Transparent, không có VLAN 998 trong bảng VLAN, running hoặc danh sách cho phép của hai trunk.

| Chế độ | Run ID | Sự kiện | Kết quả |
|---|---|---:|---|
| PLAN_ONLY | 20261219T165833_330578Z | 7 | 4 bản chụp ban đầu, 1 đích, 3 lệnh |
| APPLY | 20261219T170028_230496Z | 11 | VERIFIED_SAVED, 4/4 trước và 4/4 sau |

check_fleet.py xác nhận cả hai lượt. reviewed_run trỏ đúng preview. Lệnh gửi gồm vlan 998, name TVI_STEP9_DEMO và exit. Đối chiếu fleet_before với fleet_after sau khi bỏ dòng trống, chú thích, tiêu đề và khoảng trắng cuối dòng cho thấy hai DIST và ACC01 giữ nguyên running-config. ACC02 chỉ thêm hai dòng khai báo VLAN và tên. Console xác nhận VLAN 998 active, không có cổng được liệt kê, đúng tên trong running-config và startup-config.

Phạm vi là VLAN thử 998 trên bốn switch HQ. Các VLAN 10/20/30/99 đã tồn tại.

## Chạy lại lần 1 · 20261219T170202_835577Z

Cùng reviewed_run 20261219T165833_330578Z. ACC02 VERIFIED_NO_CHANGE, commands rỗng. Running đã chuẩn hóa khớp giữa fleet_before, before và after riêng của ACC02, vẫn có VLAN 998 tên TVI_STEP9_DEMO. Có đủ ba tệp after riêng. Ba switch còn lại khớp running giữa hai lần chụp toàn nhóm.

fleet_before 4/4, fleet_after 3/4 do NetmikoTimeoutException trên ACC02. counts chỉ đếm một đích provision thành công. summary.json và sự kiện finish đều ghi FAILED cho toàn lượt. Đã xác nhận tính lặp lại trên ACC02, chưa có lượt chạy lại hoàn chỉnh với đủ hai lần chụp toàn nhóm.

## Chạy lại lần 2 · 20261219T170327_741158Z

Cùng reviewed_run 20261219T165833_330578Z. check_fleet.py --unchanged xác nhận 11 sự kiện, 4 switch trong inventory, 1 đích và 0 lệnh. ACC02 VERIFIED_NO_CHANGE, fleet_before và fleet_after đều 4/4, kết quả COMPLETE. Running đã chuẩn hóa khớp trước và sau trên từng switch. Chỉ ACC02 có khai báo vlan 998, bản chụp riêng before/after khớp với fleet_after.

Đạt thử nghiệm tạo và chạy lại VLAN 998 trên bản demo HQ. Giữ nguyên kết quả FAILED của lần chạy lại đầu tiên. Chưa thử ghi AAA trong các lượt này.
