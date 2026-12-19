# Mốc export lab cuối — kiểm tra ngày 19/12/2026

**Đây là preflight lịch sử lúc 17:12.** Sau đó N2-dev đã được đóng, evidence post-T12 được xác nhận và đã tạo snapshot mới chứa T09. Xem [biên bản hiện hành](t14-export-import-evidence-2026-12-19.md); không dùng blocker phiên console bên dưới như trạng thái live.

Đã fast-forward checkout main tới `6e8a953`, gồm nhánh services/security/QoS và hai nhánh Người 2. Các file backup riêng trước đó vẫn giữ nguyên.

**Chưa thực hiện export/import mới hoặc mở phiên restore:** cấu hình cuối chưa được operator xác nhận đã nạp/lưu, N2-dev đang được dùng. Không dừng hoặc gửi lệnh vào console của phiên đó.

## Phân biệt các snapshot

- Snapshot `N2-T14-post-T12-20261219-1627` đã có đủ 5 mục baseline trên cả 12 switch: NTP `.11/.12`, Syslog `.11/.12`, MOTD dự kiến. Đây là kiểm tra saved config trong backup, không thay bằng chứng automation/re-run của Người 5.
- Không dùng nhận định “export ngày 19/12 thiếu 55 lệnh” cho mọi archive ngày đó. Cần chỉ rõ tên project/archive; các bản sớm hơn và bản 16:27 khác nhau.
- Bản 16:27 chưa được coi là lab cuối sau services/security/QoS. Startup-config hiện tại của một số ACC đã khác snapshot, dù vẫn đủ baseline.

## Trạng thái lúc kiểm tra 17:12 giờ Việt Nam

| Hạng mục | Bằng chứng / kết luận |
|---|---|
| N2-dev | Mở, cụm Đà Nẵng chạy; có console ngoài host tới DN-DIST01 |
| 8 switch HQ/HN đang tắt | Đọc từ bản sao disk; đủ 5 mục baseline trong startup-config, không sửa disk nguồn |
| 4 switch DN đang chạy | Không đọc/copy active disk, không chiếm console để kiểm tra |
| ACL N4 trên 4 DIST HQ/HN | Chưa thấy named ACL/gắn SVI tương ứng trong startup-config đã kiểm tra |
| SRV02 | Chưa tồn tại trong N2-dev |
| Cấu hình N4 trong repo | Vẫn DRAFT; merge main không tự nạp cấu hình vào lab |

[Preflight có timestamp và từng thiết bị](../tests/evidence/host/final-export-preflight-20261219T101251Z.json). Không suy trạng thái của 8 switch đã tắt thành running-config của 4 switch đang bật.

## Đầu vào còn thiếu và thứ tự tiếp theo

1. **Người 4 + owners cấu hình:** xác định phần services/ACL/NAT/QoS nào đã nạp, phần nào chưa làm và phạm vi được chấp nhận cho lab cuối. Nếu còn thiếu thì hoàn tất theo từng module hoặc ghi blocker/giới hạn, không gắn nhãn đã hoàn tất.
2. **Người đang vận hành N2-dev:** xác nhận cấu hình cuối đã `write memory`, Linux đã ghi file cần giữ và đã kết thúc phiên. Khi chưa có mốc này, chưa đóng bản gốc để chuyển project.
3. **Người 4:** export mới từ trạng thái đã dừng; backup startup-config, dùng `backup_post_t12.py --require-baseline` với run ID/tên mới; đối chiếu hash trước/sau import. Flag này chỉ kiểm tra baseline đã lưu, không chứng minh ACL/NAT/QoS hoặc dịch vụ đã nghiệm thu.
4. **Người 4 + Người 5:** mở một site trên bản restore mới, kiểm tra RAM và management; Người 5 thực hiện SSH/Netmiko từ Mac, ghi rõ tên project mới cùng output. Chỉ một bản N2 hoạt động tại một thời điểm.
5. **Owners + Người 5:** kiểm tra dịch vụ/chính sách theo phạm vi đã chốt rồi cập nhật T14/packaging theo evidence thật. Không đánh PASS T14 từ export/import hoặc SSH banner trên host.

Trong lúc chờ, giữ bản backup cũ và phiên gốc. Chưa đặt lịch tự đóng N2-dev hoặc tự mở bản restore.
