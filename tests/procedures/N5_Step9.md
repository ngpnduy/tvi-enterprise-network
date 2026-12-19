# Step 9 · Thử trên bản sao độc lập

Chạy từ gốc repo trên Mac. Dùng một project duy nhất có đường quản trị. Giữ bản gốc và bản dùng nghiệm thu T14 nguyên trạng. Lượt đầu chỉ đọc có thể dùng bản nhập sau T12. Với các lượt ghi, dùng bản sao riêng có thể hủy và xác nhận không có người khác sử dụng. Giữ console mở, xác minh host key qua console và kiểm tra không có thay đổi chưa lưu. Không chia sẻ backup thô.

## 1. Kiểm tra chỉ đọc

Bật đường MGMT-CLOUD, HQ-DIST01/02 và HQ-ACC01/02. Chờ VLAN 99 ổn định. Kiểm tra route qua tunnel quản trị và TCP/22. Tạo inventory riêng dưới thư mục đã được Git bỏ qua. Không ghi đè inventory mặc định.

```sh
.venv/bin/python automation/build_inventory.py TVI-HQ-DIST01 TVI-HQ-DIST02 TVI-HQ-ACC01 TVI-HQ-ACC02 > automation/backups/hq-step9.yaml
.venv/bin/python automation/auto_provision.py --inventory automation/backups/hq-step9.yaml --site HQ --fleet
```

Kỳ vọng bốn CAPTURE_COMPLETE ở fleet_before, bốn PLAN_ONLY với changes=0 và result COMPLETE. Nếu có sai lệch, đối chiếu bản T12 và dừng trước khi ghi. Chỉ khi đủ node cần xác minh mới dùng inventory toàn mạng. Chạy build_inventory.py không đối số để xem danh sách dự kiến. EDGE và DC lấy Loopback0, ISP lấy Gi0/0 phía HQ trong thiết kế. N3 phải xác nhận IP quản trị, SSH, route và nền tảng trước khi thêm. Không gán kết quả của HQ cho toàn mạng.

## 2. VLAN trên bản sao thử nghiệm

Chọn HQ-ACC02 khi VLAN 998 chưa tồn tại, chưa gán cho cổng, không được đưa qua trunk và switch không phân phối thay đổi cho switch khác qua VTP. Xác minh bằng show vlan brief, show interfaces trunk, show vtp status và show running-config | include 998. Không sửa VLAN nghiệp vụ để tạo bằng chứng.

```sh
.venv/bin/python automation/auto_provision.py --inventory automation/backups/hq-step9.yaml --device TVI-HQ-ACC02 --fleet --vlan-demo
```

Chỉ khi có đúng ba dòng vlan 998, name TVI_STEP9_DEMO và exit, chạy lại cùng lệnh kèm `--apply --reviewed-run RUN_ID` với ID của preview này. Xác minh show vlan id 998, hai thư mục fleet_before và fleet_after, rồi chạy lại lệnh apply để đo VERIFIED_NO_CHANGE. Ghi riêng bằng chứng tạo VLAN thử và kết quả VLAN 10/20/30/99 đã có sẵn. Hủy bản sao thử sau khi thu log hoặc hoàn nguyên trên console đúng VLAN vừa tạo, kiểm tra rồi lưu lại nếu cần giữ bản thử. Không xóa VLAN đã có từ trước.

## 3. AAA cục bộ trên một switch

Dùng bản sao sạch riêng sau khi N4 xác nhận tài khoản cục bộ, console và phương án khôi phục. Kiểm tra tài khoản SSH hiện tại có privilege 15 và secret đã băm loại 5, 8 hoặc 9. Không gửi dòng chứa secret. Nếu đã có chính sách AAA khác, dừng để owner đối chiếu.

```sh
.venv/bin/python automation/auto_provision.py --inventory automation/backups/hq-step9.yaml --device TVI-HQ-ACC02 --fleet --aaa-local
```

Chỉ chấp nhận kế hoạch gồm aaa new-model, aaa authentication login default local và aaa authorization exec default local hoặc 0 thay đổi khi đã khớp. Sau khi thử đường khôi phục qua console, thêm `--apply --reviewed-run RUN_ID --console-ready` vào lệnh trên. Script kiểm tra cấu hình, mở phiên SSH mới và xác minh privilege 15 trước khi lưu thay đổi. Kiểm tra phiên mới thủ công và chạy lại. Nếu lỗi sau khi ghi, running-config có thể đã đổi dù chưa lưu. Giữ console mở, dừng rollout và khôi phục bản sao sạch. Không tự động rollback. Không dùng lại ID của bước VLAN.

## 4. Đối chiếu

Lưu run ID, danh sách hostname, kết quả từng phase, tên file và số thay đổi. Đối chiếu logs/automation.log với summary.json. Nếu fleet_after thất bại, kiểm tra thiết bị đã lưu trước khi thử lại. Mỗi lượt chụp chỉ bao phủ inventory thực tế của lượt đó. Không dùng trạng thái COMPLETE để kết luận mọi thiết bị trong thiết kế đã được kiểm tra.

## 5. Kiểm tra từng lượt sau khi chạy

Thay RUN_ID bằng mã của từng lượt preview, apply và chạy lại. Dùng đúng inventory của lượt đó. Thêm --unchanged cho lượt chạy lại. Không dùng --unchanged khi đang chờ tạo VLAN hoặc cấu hình AAA.

```sh
.venv/bin/python automation/check_fleet.py RUN_ID --inventory automation/backups/hq-step9.yaml --device TVI-HQ-ACC02
```

Với inventory bốn switch và một đích, dự kiến 7 sự kiện khi preview, 11 khi apply kể cả lần chạy lại. Đối chiếu nội dung trước/sau ngoài kiểm tra tự động. Trong bản sao riêng, kiểm tra lại cả hai nhóm lệnh bằng console sau mỗi thay đổi. Nếu thấy lỗi, giữ bằng chứng và dừng trước lần ghi tiếp theo.

VLAN 998 chỉ minh họa tạo mới. Muốn chứng minh tạo bốn VLAN chuẩn trên IOS, dùng switch thử riêng với quản trị ngoài bốn VLAN, có console dự phòng, và thống nhất thiết kế với N2. Script hiện yêu cầu SVI 99 hoạt động, nên không thể dùng chính kết nối đó để tạo VLAN 99 từ đầu. Không xóa VLAN quản trị để tạo tình huống thử. Đối chiếu tên theo payload và ghi rõ phạm vi kiểm thử mô phỏng.
