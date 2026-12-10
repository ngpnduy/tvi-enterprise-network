# Template và image metadata — 10/12/2026

Recipe chỉ chứa metadata, không chứa vendor image hay credential. Image đã được đặt trên compute của host. Dùng client GNS3 **2.2.61**, remote controller **100.119.42.5:80** và chọn template đúng tên.

| Recipe | Template host | Cấu hình | Kết quả |
|---|---|---|---|
| `cisco-iosv.gns3a` | Cisco IOSv 15.9(3)M6 - 6 ports - 768 MiB | 768 MiB, 1 vCPU, 6 e1000 Gi0/0–Gi0/5 | Image khớp registry, boot/show version PASS |
| `cisco-iosvl2.gns3a` | Cisco IOSvL2 2020 - 16 ports - 1 GiB | Runtime 1024 MiB/1 vCPU/16 e1000; recipe gốc 768 MiB | Giữ image 2020 đang dùng; không suy ra các version khác đã cài |
| `arista-veos.gns3a` | Arista vEOS 4.29.2F - 6 ports - 2 GiB | 2048 MiB, 2 vCPU, 6 e1000, IDE + Aboot CD-ROM | Experimental: source label 4.29.2F, Aboot 8.0.1 đã thấy; cặp leaf/EVPN chưa PASS |

IOSv/vEOS được pin sang recipe registry v4 để phù hợp GNS3 2.2.61. Metadata registry master dùng v8 không nằm trong enum v1–7 của [schema GUI 2.2.61](https://github.com/GNS3/gns3-gui/blob/v2.2.61/gns3/schemas/appliance.json). Các recipe tùy biến dùng địa chỉ liên hệ placeholder `.invalid`; đây không phải email credential. Chưa chạy lại GUI import trong lượt công bố; template trên server đã được kiểm tra qua API.

Nguồn IOSv/IOSvL2: [GNS3 registry](https://github.com/GNS3/gns3-registry/tree/master/appliances). IOSv M6 MD5/size khớp image chính thức trong registry. vEOS/Aboot là file mirror cộng đồng, hash riêng theo [provenance host](../../tests/evidence/host/host-modules-prepared-2026-12-10.json), không phải tuyên bố đối chiếu checksum vendor.

- [IOSv hiện có](../../tests/evidence/host/iosv-template-check-2026-12-10.json), [router boot](../../tests/evidence/host/wan-host-readiness-2026-12-10.json).
- [IOSvL2 image](../../tests/evidence/host/iosvl2-image-2026-12-04.json), [switch boot](../../tests/evidence/host/lab-acc01-boot-2026-12-04.json).
- `gns3-wsl-access.nft`: filter hiện hành, API TCP80 và console5000–5099 nhận từ loopback/Tailscale.
- `gns3-tailnet.nft`: recipe lịch sử VirtualBox canary; không áp đồng thời thay filter WSL.

[Console/project và image filenames](../../docs/host-modules-handoff-2026-12-10.md). Nếu không thấy template trong client, kiểm tra đang dùng đúng remote controller; template của controller khác không tự trở thành template trên host này.
