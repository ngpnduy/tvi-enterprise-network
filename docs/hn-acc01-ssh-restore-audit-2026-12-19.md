# HN-ACC01: đối chiếu NVRAM khi SSH Disabled — 19/12/2026

## Bổ sung sau boot — 22:55 giờ Việt Nam

Member đã thu metadata rồi dừng **riêng HN-ACC01**; API xác nhận node Stop trước/sau khi host lấy bản sao. Không gửi lệnh vào guest hoặc đổi cấu hình. Các node khác giữ nguyên trạng thái chạy.

- Metadata member chuyển qua người dùng: SSH Disabled/version 2.0, SECSH keys NONE; chỉ thấy `TP-self-signed-4294967295`, không thấy `TVI-HN-ACC01.tvi.lab`. Không có dòng LOCKED/protected. Đây là metadata được báo lại, chưa có raw CLI trong tin nhắn này.
- **Startup-config sau boot khớp byte-for-byte với nguồn 20:02:** SHA-256 `5d3817f1a12c10a9da06a4a75fdf2e01cd679f4ddfcfbdd4b5cafb8ce5626faf`.
- **NVRAM native sau boot/session/stop khác 39 byte**, vẫn dài 524.288 byte. SHA-256 mới `8afa1f0902b223e1a48203b3f472905cc855892fd763de63ae2317356fff46a9`. Chưa diễn giải 39 byte này thành trường dữ liệu hay khóa; chưa xác định lúc nào trong boot/session/stop phát sinh thay đổi.
- `dir nvram` báo startup 3176 byte, đúng bằng payload nén trong bản nguồn 20:02; bản giải nén là 6170 byte. Không có dấu hiệu cắt startup từ con số này. `private-config` 1922 byte không chứng minh khóa SSH được chỉ định có trong đó.
- Tổng dung lượng IOS báo 262144 byte và độ dài file backing native 524288 byte là hai phép đo khác nhau. Chỉ riêng sự khác nhau này chưa chứng minh NVRAM bị cắt hoặc hỏng.

**Kết luận vẫn giới hạn:** export/import đã giữ nguyên NVRAM trước boot. Sau boot có thay đổi nhỏ trong blob và metadata runtime không thấy khóa SSH được chỉ định; chưa đủ cơ sở chốt nguyên nhân hoặc quy 39 byte thay đổi cho RSA. HN-ACC01 được **để Stop**, không tạo lại khóa, không write memory/reload từ phía host.

## Kết luận hiện tại

**Toàn bộ file `nvram` native nguồn và bản đọc lại sau import trước boot khớp byte-for-byte ở cả hai snapshot.** Disk HN-ACC01 nằm trong archive cũng khớp byte-for-byte với disk nguồn đã backup. Tại lần kiểm tra nguồn lúc 15:39 UTC, N2-dev đang đóng và disk của node này vẫn khớp snapshot 20:02.

Chưa có bằng chứng dữ liệu NVRAM bị thay đổi trong bước export/import. Kết quả này **không chứng minh khóa RSA đã được IOS lưu và nạp thành công**. Nguyên nhân SSH Disabled vẫn cần xác minh trạng thái khóa trên thiết bị; không kết luận mất khóa chỉ từ startup-config hoặc sự xuất hiện của tên khóa.

## Bằng chứng đã đo, không sửa thiết bị

[Manifest audit](../tests/evidence/host/HN-ACC01-nvram-audit-2026-12-19.json) chứa checksum đầy đủ, phương pháp và giới hạn. Mỗi file NVRAM được so sánh có **524.288 byte**.

| Snapshot | SHA-256 của NVRAM nguồn và restore | Kết quả |
|---|---|---|
| Post-T12 16:27 | `d2536c0fe9a3ab3f7fc64357da8dde1ceab1e1f56c958d0e86d76ed7e8c105be` | Khớp toàn bộ |
| Post-T09 20:02 | `1ef3a2323a1709b02e3ea9fa4cc1727e3a7ec434e8a2328256991994a9caaa0b` | Khớp toàn bộ |

Disk overlay của nguồn 20:02, member tương ứng trong archive và nguồn đang đóng hiện tại đều có SHA-256:

```text
80b801f019a6605e0ed57b1d38af841e23dc41b44bb54c0cbb1c14b4918557c9
```

Base image IOSvL2 khớp hash đã ghi lúc export ở lần kiểm tra đầu. Bảng trên dùng bản NVRAM trích lưu **trước lần boot đầu tiên**; bản sau boot được ghi riêng ở phần bổ sung. Không đọc/copy disk khi HN-ACC01 đang chạy. Hai snapshot có cấu hình T09 khác nhau nên việc hash NVRAM 16:27 khác 20:02 không tự chỉ ra phần khóa bị thay đổi.

## Vì sao startup-config khớp vẫn chưa đủ?

Startup của cả hai snapshot đều có tham chiếu `ip ssh rsa keypair-name TVI-HN-ACC01.tvi.lab`. Đây là tên khóa được cấu hình sử dụng, không phải xác nhận khóa đang tồn tại hoặc được IOS nạp.

Cisco mô tả khóa RSA được lưu trong phần private configuration của NVRAM khi ghi cấu hình xuống NVRAM. Vì vậy cần phân biệt cấu hình SSH, trạng thái khóa đã lưu và trạng thái khóa đang được thiết bị sử dụng. [Cisco IOS command reference](https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/security/a1/sec-a1-cr-book/sec-cr-c4.html).

## Metadata console đã đề nghị và đã được member cung cấp

Các lệnh chỉ đọc đã đề nghị cho người giữ console:

```text
show ip ssh
show crypto key mypubkey rsa | include Key name|Key type|Usage|protected|LOCKED|Storage
dir nvram:
```

Lệnh `show crypto key mypubkey rsa` hiển thị metadata/public keys; bộ lọc trên chỉ giữ nhãn, loại, usage và trạng thái khóa. [Cisco command reference](https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/security/s1/sec-s1-cr-book/sec-cr-s3.html). Không cần cung cấp private key hoặc nội dung `private-config`.

Member đã cung cấp metadata và xác nhận dừng riêng node; phần bổ sung ghi đối chiếu disk sau đó. Không mở bản gốc có IP/MAC trùng trong khi các node khác của bản restore đang hoạt động. Chưa tự khởi động lại HN-ACC01 hoặc chọn phương án sửa khóa.

Host audit không gửi lệnh vào console, không tự dừng node hoặc sửa cấu hình/tạo/xóa/nhập khóa; member đã dừng node để host đọc bản sao. Báo cáo metadata SSH và HQ 4/4 là thông tin member chuyển qua người dùng; chưa được coi là lượt kiểm thử lại do host agent thực hiện.
