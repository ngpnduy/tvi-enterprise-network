# Backup 12 switch campus từ Mac ngày 12/12/2026

**PASS cho 12/12 switch trong inventory.** Bảng ghi lượt thành công mới nhất trên từng switch sau khi chọn khóa RSA 2048 bit. Ba cột cuối tính bằng byte.

| Switch | VLAN 99 | Run ID UTC | running-config | version | ip-interface-brief |
|---|---|---|---:|---:|---:|
| TVI-HQ-DIST01 | 10.10.1.2 | `20261212T095351_179378Z` | 10422 | 1701 | 2268 |
| TVI-HQ-DIST02 | 10.10.1.3 | `20261212T095357_472945Z` | 9870 | 1701 | 2268 |
| TVI-HQ-ACC01 | 10.10.1.11 | `20261212T095344_394144Z` | 5378 | 1699 | 1458 |
| TVI-HQ-ACC02 | 10.10.1.12 | `20261212T094642_504075Z` | 5519 | 1699 | 1458 |
| TVI-DN-DIST01 | 10.30.1.2 | `20261212T105629_095020Z` | 10702 | 1702 | 2349 |
| TVI-DN-DIST02 | 10.30.1.3 | `20261212T110319_884777Z` | 10268 | 1702 | 2349 |
| TVI-DN-ACC01 | 10.30.1.11 | `20261212T110540_003615Z` | 5315 | 1699 | 1458 |
| TVI-DN-ACC02 | 10.30.1.12 | `20261212T110710_791424Z` | 5319 | 1699 | 1458 |
| TVI-HN-DIST01 | 10.20.1.2 | `20261212T102019_402028Z` | 10702 | 1701 | 2349 |
| TVI-HN-DIST02 | 10.20.1.3 | `20261212T102243_526589Z` | 10268 | 1702 | 2349 |
| TVI-HN-ACC01 | 10.20.1.11 | `20261212T102438_865498Z` | 5315 | 1699 | 1458 |
| TVI-HN-ACC02 | 10.20.1.12 | `20261212T102602_186678Z` | 5319 | 1699 | 1458 |

Mỗi log có CONNECTED, ba CAPTURED và CAPTURE_COMPLETE. Đã đối chiếu hostname, SSHv2, keypair theo hostname với hậu tố .tvi.lab, dòng end cuối cấu hình, phiên bản IOS và IP VLAN 99 up/up. Cả 36 tệp chụp có quyền 0600. Git bỏ qua các tệp chụp và 12 log của các lượt trên.

Chi tiết theo site gồm [HQ](HQ_backup_2026-12-12.md), [Hà Nội](HN_backup_2026-12-12.md) và [Đà Nẵng](DN_backup_2026-12-12.md). Đây là các lượt chạy riêng theo thiết bị. T13 còn cần chứng minh chương trình tiếp tục với thiết bị khác khi có lỗi trong cùng lượt chạy. Chưa thử khôi phục từ các tệp này.
