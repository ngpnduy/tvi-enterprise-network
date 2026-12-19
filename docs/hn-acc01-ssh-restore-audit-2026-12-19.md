# HN-ACC01: đối chiếu NVRAM khi SSH Disabled — 19/12/2026

## Kết luận hiện tại

**Toàn bộ file `nvram` native nguồn và bản đọc lại sau import khớp byte-for-byte ở cả hai snapshot.** Disk HN-ACC01 nằm trong archive cũng khớp byte-for-byte với disk nguồn đã backup. N2-dev hiện đang đóng và disk của node này vẫn khớp snapshot 20:02.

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

Base image IOSvL2 vẫn khớp hash đã ghi lúc export. Bản NVRAM restore được dùng ở đây là bản trích lưu **trước lần boot đầu tiên**; chưa đọc/copy disk của HN-ACC01 đang chạy. Hai snapshot có cấu hình T09 khác nhau nên việc hash NVRAM 16:27 khác 20:02 không tự chỉ ra phần khóa bị thay đổi.

## Vì sao startup-config khớp vẫn chưa đủ?

Startup của cả hai snapshot đều có tham chiếu `ip ssh rsa keypair-name TVI-HN-ACC01.tvi.lab`. Đây là tên khóa được cấu hình sử dụng, không phải xác nhận khóa đang tồn tại hoặc được IOS nạp.

Cisco mô tả khóa RSA được lưu trong phần private configuration của NVRAM khi ghi cấu hình xuống NVRAM. Vì vậy cần phân biệt cấu hình SSH, trạng thái khóa đã lưu và trạng thái khóa đang được thiết bị sử dụng. [Cisco IOS command reference](https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/security/a1/sec-a1-cr-book/sec-cr-c4.html).

## Kiểm tra tiếp qua console đang được member giữ

Nhờ người đang dùng console thu output chỉ đọc:

```text
show ip ssh
show crypto key mypubkey rsa | include Key name|Key type|Usage|protected|LOCKED|Storage
dir nvram:
```

Lệnh `show crypto key mypubkey rsa` hiển thị metadata/public keys; bộ lọc trên chỉ giữ nhãn, loại, usage và trạng thái khóa. [Cisco command reference](https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/security/s1/sec-s1-cr-book/sec-cr-s3.html). Không cần cung cấp private key hoặc nội dung `private-config`.

Giữ nguyên trạng thái lỗi trong lúc thu evidence. Sau khi owner kết thúc phiên và thống nhất thời điểm dừng riêng node, mới đối chiếu thêm bản NVRAM sau boot để phân biệt thay đổi khi boot với trạng thái đã lưu từ nguồn. Không mở bản gốc có IP/MAC trùng trong khi bản restore đang hoạt động.

Lượt audit này không gửi lệnh vào console đang có người dùng, không dừng node, không sửa cấu hình hoặc tạo/xóa/nhập khóa. Báo cáo SSH Disabled và HQ 4/4 là thông tin member chuyển qua người dùng; chưa được coi là lượt kiểm thử lại do host agent thực hiện.
