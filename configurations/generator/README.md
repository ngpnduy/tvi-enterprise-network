# Generator cấu hình WAN/DC — Người 3

`gen_wan_dc.py` đọc địa chỉ/port từ `design/ip-plan.csv` và `design/link-map.csv` (design-v1 của Người 1, D17) và chỉ thêm phần của Người 3 (ASN, chính sách BGP, IPsec, EVPN). Muốn đổi địa chỉ: Người 1 sửa `design/tools/gen_design.py` → chạy lại → chạy script này. **Không sửa tay file `*_intended.cfg`.** File cấu hình được xuất ở dạng ASCII (bỏ dấu) để dán qua console IOS/EOS không lỗi.

```bash
# từ thư mục gốc repo
python3 configurations/generator/gen_wan_dc.py --check   # chỉ kiểm tra
python3 configurations/generator/gen_wan_dc.py           # kiểm tra + ghi file
```

## Đầu ra

| File | Nội dung |
|---|---|
| `configurations/isp/TVI-ISP{A,B}-R01_intended.cfg` | Hai ISP mô phỏng (IOSv), default-originate, Internet giả lập |
| `configurations/{hq,hanoi,danang}/TVI-*-EDGE0{1,2}_intended.cfg` | WAN edge: eBGP ISP, GRE/IPsec IKEv2, eBGP overlay, iBGP, OSPF biên site |
| `configurations/dc/TVI-HQ-{SPINE,LEAF}0{1,2}_intended.cfg` | Fabric vEOS: OSPF underlay, iBGP EVPN (spine RR), VXLAN L2VNI + L3VNI, border VRF |
| `lab/modules/dc/poc-2node/*_poc.cfg` | PoC EVPN 2 leaf nối thẳng (N3.1), không spine |
| `lab/modules/wan/sim-lan-loopbacks.cfg` | Loopback giả lập LAN khi thử WAN độc lập (N3.2) |
| `lab/modules/wan/TVI-INET-SRV01_setup.sh` | Lệnh dựng server Internet giả lập |
| `docs/wan-dc/N3_dist_side_snippets.cfg` | Cấu hình phía DIST cần khớp (Người 1/Người 2 nhập) |

## Bộ kiểm tra tự động (chạy trước khi ghi file)

- Mọi địa chỉ trên interface có trong `ip-plan.csv` và thuộc đúng thiết bị.
- Mỗi `neighbor X remote-as Y` trỏ tới IP có thật, đúng ASN, và phía kia có câu lệnh neighbor ngược lại.
- Mỗi `tunnel destination` là IP WAN của edge đầu kia tunnel, và có static host route ghim qua đúng ISP.
- Hai leaf có cùng bảng VLAN→VNI; không có secret thật trong file.

Bộ kiểm tra chỉ chứng minh **tính nhất quán của file**, không thay cho test trên IOSv/vEOS (T06, T07, T11).

## Secret

File commit chứa `<<IKEV2_PSK>>`. Trước khi dán vào thiết bị:

```bash
export TVI_IKEV2_PSK='<khóa chia sẻ riêng trong nhóm, >=16 ký tự>'   # PowerShell: $env:TVI_IKEV2_PSK="..."
python3 configurations/generator/render_secrets.py   # ghi vào configurations/rendered/ (đã .gitignore)
```

Dán bản rendered xong thì xóa thư mục `configurations/rendered/`. Không gửi khóa qua repo/issue.

## Người 4: `gen_n4.py`

Sinh `configurations/n4/` từ `design/ip-plan.csv` và `design/access-policy.csv`: ACL, relay, NAT, QoS, cấu hình SRV01/SRV02. Chạy `--check` để xem file trong repo có khớp nguồn không. Cách nạp: [configurations/n4/README.md](../n4/README.md).
