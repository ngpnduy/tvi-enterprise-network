# T14: bản backup sau T12 — 19/12/2026

**Cập nhật sau kiểm thử:** bản 16:27 đã được Mac xác thực 12/12; [biên bản mới](t14-export-import-evidence-2026-12-19.md) có checksum và 12 cặp startup hash. Bản chứa T09 tiếp theo là **`N2-T14-post-T12-T09-20261219-2002`**, đang đóng/chờ recheck. Trạng thái trong phần dưới mô tả thời điểm bàn giao bản 16:27.

## Project để kiểm thử

**Dùng `N2-T14-post-T12-20261219-1627`**, UUID `749b583a-93c2-4f34-a7f5-868c3a513d9c`, trên GNS3 **2.2.61**, server **`100.119.42.5:80`**, qua Tailscale. Credential dùng tài khoản GNS3 đã chia sẻ riêng.

Bản này được export mới sau khi owner chuyển lời xác nhận T12 hoàn tất và đã lưu cấu hình trên 12 switch HQ/HN/DN. Khi bắt đầu backup, `N2-dev` đã đóng. Bản trước `N2-T14-restore-20261219` là snapshot cũ, không dùng để kiểm thử kết quả T12 vừa hoàn thành.

## Đã thực hiện và kiểm tra

- Export `N2-dev` thành archive riêng **36.574.106 byte**, kiểm tra CRC/SHA256, không kèm base images.
- Backup startup-config đã lưu của **12 switch campus**, cùng 3 switch LAB và 4 router: **19 thiết bị Cisco**. Lấy từ NVRAM trong disk đã dừng, không dùng lại cấu hình cũ trong Git. Có cả bản text và native NVRAM riêng.
- Import thành UUID mới, khớp **32 node / 47 link**. Đọc lại startup-config của cả 19 thiết bị từ disk đã import: SHA256 khớp bản backup.
- Hash 19 Cisco overlay gốc không đổi; tên node và các đầu link của topology gốc không đổi. Không boot hay sửa cấu hình bản gốc trong lượt này.
- Sau bàn giao, **bản gốc và bản mới đều đóng**, không node nào được bật để kiểm thử runtime trong lượt này. GNS3/Tailscale vẫn hoạt động khi kiểm tra.

[Manifest và checksum](../tests/evidence/host/T14-t14-post-t12-20261219T092731Z.json) là bằng chứng cho lượt này. Các kết quả runtime HQ trước đó thuộc snapshot cũ, không được tính thành kết quả của bản sau T12.

## File backup riêng

Thư mục trên máy host: `lab/runtime/t14-post-t12-20261219T092731Z/` trong checkout. Thư mục này được Git ignore.

| File/thư mục | Nội dung |
|---|---|
| `N2-dev-post-T12-private.gns3project` | Portable project export mới |
| `startup-configs-private.zip` | 19 startup-config text, 19 native NVRAM và manifest |
| `startup-configs/`, `startup-native/` | Bản backup từng thiết bị |
| `saved-device-disks/` | 19 Cisco overlay gốc; còn phụ thuộc base image |
| `restored-check/` | Startup-config đọc lại từ bản import để đối chiếu |

Có thể tải hai file qua API đã có đăng nhập. Ví dụ trên Mac, thay `GNS3_USERNAME` bằng username đã được cấp; `curl` sẽ hỏi password:

```bash
curl --fail --user GNS3_USERNAME --output startup-configs-private.zip \
  'http://100.119.42.5:80/v2/projects/749b583a-93c2-4f34-a7f5-868c3a513d9c/files/t14-artifacts/startup-configs-private.zip'

curl --fail --user GNS3_USERNAME --output N2-dev-post-T12-private.gns3project \
  'http://100.119.42.5:80/v2/projects/749b583a-93c2-4f34-a7f5-868c3a513d9c/files/t14-artifacts/N2-dev-post-T12-private.gns3project'
```

Hai đường tải đã được kiểm tra có authentication và khớp checksum trên host; đây không phải xác nhận tải thử từ máy Mac. Backup có cấu hình/secret thật: chỉ chia sẻ trong nhóm được cấp quyền, không commit file ZIP/config/NVRAM/archive lên Git.

Khôi phục trên host khác cần cung cấp riêng bốn image đúng checksum trong manifest: IOSvL2 2020, IOSv 15.9(3)M6, Ubuntu Noble và `TVI-HQ-SRV01-offline-seed.iso`. Host hiện tại đã có các file này. Archive không phải bản sao toàn bộ host hoặc base images.

## Bước kiểm thử của nhóm

1. Kiểm tra `N2-dev` và các bản N2 restore khác đều đóng; chỉ mở bản **post-T12** nêu trên. Bản gốc giữ nguyên. Hai bản có IP/MAC trùng nhau nên không chạy đồng thời.
2. Mở console bằng GNS3 client trên đúng remote server; chọn node → Console. Port lấy từ GUI/API sau khi mở, không dùng port snapshot cũ.
3. Chạy HQ, HN, DN theo lượt và kiểm tra tài nguyên trước khi bật thêm node. Không bật toàn bộ 12 switch trên laptop 16 GB. Các wrapper HQ cũ đang cố định tên snapshot cũ; không dùng chúng để mở bản post-T12 này.
4. Người 5 chạy lại SSH/Netmiko read-only và đối chiếu baseline T12; Người 2 kiểm tra LAN/Po1/FHRP/snooping/DAI theo phạm vi đã thống nhất. Client xin lại DHCP để tạo lại binding động sau restore.
5. Ghi project/thiết bị, người thử, timestamp và output. Đóng bản restore sau phiên rồi mới mở lại bản gốc. Thay đổi trên bản copy không tự chuyển vào `N2-dev`.

**Kết quả sau bàn giao:** [Người 5 đã thử từ Mac](../tests/evidence/automation/T14_post_T12.md) đủ 12/12, running-config/VLAN khớp T12 và PLAN_ONLY 0 lệnh; HQ DHCP/DNS đạt. Kết hợp host manifest, mốc recovery post-T12 đạt trong phạm vi đã đo. Bản T09 mới hơn vẫn chờ kiểm tra các ACC thay đổi và owner sign-off; các kết quả cũ không tự chuyển sang bản mới.

## Lặp lại backup ở một mốc mới

Owner chạy trong Ubuntu WSL bằng root, khi `N2-dev` đã đóng và cấu hình đã lưu. Cần `qemu-img`, `mtools`, `gzip`; chọn run ID/tên mới, không ghi đè bản đang có:

```bash
python3 lab/scripts/backup_post_t12.py \
  --run-id t14-post-t12-YYYYMMDDTHHMMSSZ \
  --restore-name N2-T14-post-T12-YYYYMMDD-HHMM
```

Script tạo startup-config riêng, export/import và manifest metadata; việc đóng ZIP và cung cấp file tải có authentication là bước đóng gói riêng của host owner. Không tự bật guest hoặc chạy automation T12.
