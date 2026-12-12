# T09 · Bảo vệ PC10 trên ACC01

Áp dụng lần lượt tại HQ, Hà Nội và Đà Nẵng. Chỉ dùng khi Gi1/0 là access VLAN 10, Gi0/0 và Gi0/1 lên DIST, DHCP relay đã hoạt động và chưa có chính sách snooping/DAI/port security khác. Ghi lại cấu hình cũ trước khi làm. Giữ console GNS3 mở.

| Site | Mạng PC10 | Gateway |
|---|---|---|
| HQ | 10.10.20.0/23 | 10.10.20.1 |
| HN | 10.20.14.0/25 | 10.20.14.1 |
| DN | 10.30.15.0/25 | 10.30.15.1 |

## 1. Học binding

Kiểm tra PC10 nhận DHCP trước khi đổi switch. Không bật DAI nếu có máy IP tĩnh chưa có ngoại lệ trên VLAN 10. Tùy chọn 82 và trust có phạm vi rộng hơn VLAN 10 nên phải rà soát lại khi mở rộng.

```text
configure terminal
interface range Gi0/0 - 1
 ip dhcp snooping trust
 ip arp inspection trust
 exit
interface Gi1/0
 switchport port-security maximum 2
 switchport port-security violation restrict
 switchport port-security
 exit
no ip dhcp snooping information option
ip dhcp snooping vlan 10
ip dhcp snooping
end
```

Trên PC10 chạy `ip dhcp` rồi `show ip`. Đối chiếu IP và MAC hiện tại với `show ip dhcp snooping binding` trên ACC01. Chỉ tiếp tục nếu khớp VLAN 10 và Gi1/0.

## 2. Kiểm tra ARP

```text
configure terminal
ip arp inspection vlan 10
end
show ip arp inspection vlan 10
show port-security interface Gi1/0
show ip arp inspection statistics vlan 10
```

PC10 chạy `dhcp -r`, `show ip`, `clear arp`, ping gateway rồi `ping tvi-hq-srv01.lab.tvi.test`. Xác nhận DNS và DHCP server 10.10.2.11, binding đúng, DAI hoạt động và ARP hợp lệ được chuyển tiếp, không tăng số vi phạm. Ghi kết quả trước khi lưu. Sau khi khởi động lại switch, kiểm tra lại binding động và xin lại DHCP nếu cần.

## Hoàn nguyên khi lỗi

Chỉ dùng với cấu hình ban đầu mặc định. Nếu đã có chính sách riêng, khôi phục theo bản ghi ban đầu.

```text
configure terminal
no ip arp inspection vlan 10
no ip dhcp snooping vlan 10
no ip dhcp snooping
ip dhcp snooping information option
interface range Gi0/0 - 1
 no ip arp inspection trust
 no ip dhcp snooping trust
 exit
interface Gi1/0
 no switchport port-security
 no switchport port-security maximum
 no switchport port-security violation
end
```

Khôi phục chế độ IP ban đầu của PC10. Kiểm tra lại gateway và cấu hình các cổng trước khi kết thúc.
