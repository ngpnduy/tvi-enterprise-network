# Template switch mẫu cho Người 2

`cisco-iosvl2.gns3a` là template text từ [GNS3 registry chính thức](https://github.com/GNS3/gns3-registry/blob/master/appliances/cisco-iosvl2.gns3a), tải ngày 03/12/2026. Recipe không chứa image. Đến ngày 04/12, image IOSvL2 2020 đã tải/khớp registry và import lên host; các phiên bản khác trong recipe vẫn chỉ là danh sách được hỗ trợ, không phải file đã cài.

| Thuộc tính | Giá trị từ template |
|---|---|
| Adapter | 16, đáp ứng yêu cầu ít nhất 12 |
| Adapter type | `e1000` |
| RAM mỗi switch | 768 MiB |
| Console | Telnet |
| Port name | `Gi{1}/{0}`, mỗi nhóm 4 port |
| KVM | `require` |
| SHA-256 template | `efdae714349fc87ed25b740cb17d450d4994c6802887604bbd7e9ecc5691ff2a` |

Host WSL2 hiện đã chạy GNS3/QEMU KVM thật; [runbook](../wsl-host-runbook.md). VM VirtualBox cũ không có KVM và đã tắt. Việc lưu template chưa phải bằng chứng switch đã boot. Khi có file image ứng viên, Người 4 ghi tên/version/hash và import; Người 2 kiểm tra tính năng và bật SSH trên switch mẫu. Không yêu cầu Người 2 kiểm tra image trên host trước khi host có thể chạy nó.

Đối chiếu tên cổng thực tế trước khi nối Cloud vào `LAB-ACC01 Gi2/0`. Người 2 giữ cấu hình cổng/VLAN; Người 4 giữ phần host và kết nối Cloud. GNS3 WSL có service memory cap 4 GiB; 3 switch x 768 MiB cần đo footprint thực, chạy module theo lượt khi cần. Chưa có image nên chưa đo ba IOSvL2 đồng thời.

`gns3-tailnet.nft` là input filter của GNS3 VM: chỉ tác động `tailscale0`, cho TCP 80, TCP 5000–10000 và ICMP control traffic, cả IPv4/IPv6. Bảng riêng `inet tvi_gns3_tailnet` không sửa bảng của Docker/libvirt/Tailscale và không thay forwarding. Đã kiểm tra cú pháp và cài qua `tvi-gns3-tailnet.service`; trạng thái active/enabled nằm trong evidence bàn giao Người 2. SSH thiết bị lab vẫn cần management connection/route riêng.

`gns3-wsl-access.nft` là filter của host WSL hiện tại: API TCP 80 và console 5000–5099 chỉ nhận trên loopback/Tailscale. `gns3-tailnet.nft` phía trên giữ làm lịch sử VirtualBox, không phải filter hiện hành.

## Image đã import — 04/12

IOSvL2 2020 đã tải từ mirror cộng đồng và khớp MD5/size registry; [provenance](../../tests/evidence/host/iosvl2-image-2026-12-04.json). Template runtime dùng **1024 MiB/1 vCPU**, 16 e1000 (recipe gốc 768 MiB giữ nguyên để đối chiếu). Cả ba node boot đủ Gi0/0–Gi3/3; feature probes do Người 2 thực hiện. [Thông tin truy cập hiện tại](../../docs/member2-host-handoff.md).
