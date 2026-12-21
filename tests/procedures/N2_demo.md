# Kịch bản demo Người 2: T02, T03, T09

Demo trên `TVI-Final-Integrated`, site Đà Nẵng, khoảng 10–12 phút. Chọn ĐN vì đây là site nhỏ nhất và ngày 21/12 vừa chạy lại đủ T02/T03/HTTP trên đó. Mỗi phần có lệnh, kết quả mong đợi theo bằng chứng đã nộp và một câu giải thích ngắn.

Không `write memory` trong lúc demo. Mọi thay đổi đều làm tạm rồi trả lại như cũ ở phần cuối.

## Chuẩn bị (trước giờ demo 10 phút)

Báo nhóm trước khi vào Final. Bật từng node, mỗi lần 2 node, cách nhau khoảng 30 giây. Không bấm Start all.

| Node | Console (Final, 21/12) | Dùng cho |
|---|---|---|
| TVI-DN-DIST01 | 5041 | T02, T03 |
| TVI-DN-DIST02 | 5043 | T02, T03 |
| TVI-DN-ACC01 | 5045 | T09 (PC10 Gi1/0 VLAN 10, PC20 Gi1/1 VLAN 20) |
| TVI-DN-PC10 | 5049 | ping |
| TVI-DN-PC20 | 5051 | ping |

Port có thể đổi nếu project được mở lại. Xem lại cột Console trong Topology Summary trước khi demo.

DAI đang bật trên VLAN 10 nên PC10 phải có lease DHCP thì mới qua được gateway. Relay của ĐN trỏ về SRV01 ở HQ (`ip helper-address 10.10.2.11`), nên cần đường WAN và SRV01 đang chạy. Hỏi An xem những node đó đã bật chưa. Kiểm tra trước:

```
TVI-DN-PC10> dhcp
TVI-DN-PC10> show ip
TVI-DN-ACC01# show ip dhcp snooping binding
```

Mong đợi: PC10 có IP trong 10.30.15.0/25, gateway 10.30.15.1, và bảng binding có MAC của PC10 trên Gi1/0 VLAN 10. Nếu PC10 không nhận được DHCP thì phải sửa phần này trước, nếu không phần T03 IPv4 và T09 sẽ hỏng vì DAI chặn.

Ghi IP của PC20 (`show ip` trên PC20) để dùng ở phần B. IPv6 của PC20 là `2001:db8:30:20::11`.

## A. T02: mất một dây của Po1 (3 phút)

1. Trạng thái bình thường, trên DIST01:

   ```
   show etherchannel summary | begin Group
   show spanning-tree vlan 10 | include Root|Po1
   show interfaces trunk
   ```

   Mong đợi: `Po1(SU)` với `Gi0/0(P) Gi0/1(P)`. DIST01 là root (priority 24576). Trunk native VLAN 999, VLAN 999 không có trong danh sách allowed.

2. Trên DIST01 chạy ping dài tới SVI VLAN 99 của DIST02:

   ```
   ping 10.30.1.3 repeat 100000 timeout 1
   ```

3. Trong GNS3, chuột phải vào dây Gi0/1 DIST01–DIST02 → **Suspend**. Đợi khoảng 30 giây rồi chuột phải → **Resume**.
4. Ctrl+Shift+6 để dừng ping, rồi `show etherchannel summary | begin Group`.

Mong đợi: ping gần như không gián đoạn. Ngày 14/12 ĐN mất 8 gói khi ngắt Gi0/1, phần lớn rơi vào lúc nối lại. Sau khi resume, Po1 trở về `SU` với hai cổng `(P)`.

Câu giải thích: "Hai dây gom thành một Po1 bằng LACP. Mất một dây thì lưu lượng dồn sang dây còn lại, STP không phải tính lại vì Po1 vẫn là một cổng logic."

Không demo bằng lệnh `shutdown` ở một đầu. Trên IOSvL2, đầu bên kia vẫn báo `up`, switch còn chia gói vào cổng `suspended` và mất ping (xem [T02](../evidence/lan/T02_LACP_2026-12-14.md)). Nếu bị hỏi thì giải thích đây là giới hạn của switch ảo. Muốn tắt một dây bằng lệnh thì phải `shutdown` cả hai đầu.

## B. T03: gateway dự phòng (4 phút)

### IPv4 (HSRPv2), PASS

1. Trên DIST01 và DIST02:

   ```
   show standby brief
   ```

   Mong đợi: DIST01 Active (priority 110), DIST02 Standby, VIP `.1` ở mỗi VLAN.

2. Trên PC10 ping liên tục sang PC20:

   ```
   TVI-DN-PC10> ping <IP PC20> -t
   ```

3. Trên DIST01 tắt SVI của hai VLAN:

   ```
   configure terminal
    interface range Vlan10, Vlan20
     shutdown
   end
   ```

4. Trên DIST02 chạy `show standby brief`. DIST02 phải lên Active.
5. Sau khoảng 30 giây, bật lại SVI trên DIST01 (`no shutdown`). DIST01 chỉ giành lại Active sau khoảng 60 giây vì `preempt delay minimum 60`. Đợi đủ rồi mới dừng ping.

Mong đợi: theo hai lượt đo ngày 15/12, mất 2 gói khi chuyển sang DIST02 và 2 gói khi DIST01 lấy lại, tổng 156/160.

Câu giải thích: "PC dùng gateway ảo .1 và MAC ảo. Khi DIST01 hỏng, DIST02 nhận cả IP lẫn MAC ảo nên PC không phải đổi gì. Delay 60 giây để DIST01 kịp học xong OSPF trước khi lấy lại vai trò."

### IPv6 (VRRPv3), FAIL do IOSvL2

Phần này chỉ nói, không bắt buộc chạy. Nếu giảng viên muốn xem thì làm như sau:

1. Trên DIST02:

   ```
   configure terminal
    interface range Vlan10, Vlan20
     shutdown
   end
   ```

2. Trên PC10 chạy `ping 2001:db8:30:20::11`. Mong đợi 0/10, DIST01 vẫn là MASTER VRRP.
3. Bật lại SVI trên DIST02 (`no shutdown`). Ping IPv6 thông lại.

Câu giải thích: "VRRP chuyển vai trò đúng nhưng IOSvL2 không định tuyến gói IPv6 gửi tới MAC ảo. Bộ đếm IPv6 forwarded của DIST01 giữ ở 0, ACL trên Vlan10 cũng không tăng match, nên gói không lên tới tầng L3. Bọn em đã thử ở cả ba site, cho kết quả giống nhau. `standby use-bia` sửa được nhưng mất khoảng 26 gói mỗi lần chuyển, nên nhóm giữ VRRPv3 (D11) và ghi đây là giới hạn của lab. Thiết bị thật thì không bị lỗi này." Bằng chứng: [T03](../evidence/lan/T03_FHRP_2026-12-15.md), [Final ĐN](../evidence/lan/Final_DN-HQ_2026-12-21.md).

## C. T09: DHCP snooping, DAI, port security (3 phút)

1. Trên ACC01:

   ```
   show ip dhcp snooping
   show ip dhcp snooping binding
   show ip arp inspection vlan 10
   show port-security interface Gi1/0
   ```

   Mong đợi: snooping bật ở các VLAN user, Gi0/0 và Gi0/1 (uplink) là trusted. Binding có PC10. DAI Active trên VLAN 10. Port security `Secure-up`, maximum 2, chế độ `restrict`.

2. Giả IP trên PC10:

   ```
   TVI-DN-PC10> ip 10.30.15.50/25 10.30.15.1
   TVI-DN-PC10> ping 10.30.15.1
   ```

   Mong đợi: không ping được gateway.

3. Trên ACC01 chạy `show ip arp inspection statistics vlan 10`. Cột drop phải tăng, và log báo `%SW_DAI-4-DHCP_SNOOPING_DENY`.
4. Trả PC10 về DHCP:

   ```
   TVI-DN-PC10> dhcp
   TVI-DN-PC10> ping 10.30.15.1
   ```

   Mong đợi: ping thông lại.

Câu giải thích: "Snooping ghi lại IP nào được cấp cho MAC nào ở cổng nào. DAI dùng bảng đó để bỏ ARP không khớp, nên PC tự đặt IP sẽ không ra được mạng. Port security giới hạn số MAC trên một cổng."

Không demo MAC lạ hoặc DHCP server giả trên Final, vì phải sửa cấu hình cổng. Nếu bị hỏi thì chỉ vào bằng chứng: MAC lạ bị chặn với violation 3 ở cả ba site ([T09](../evidence/lan/T09_ACC01_2026-12-14.md)). DHCPOFFER giả bị chặn trong canary của Người 4. RA Guard không gắn được lên cổng trên IOSvL2 ([RA guard](../evidence/lan/RA_guard_2026-12-18.md)).

## Hoàn nguyên sau demo

Trên DIST01, DIST02 và ACC01:

```
show archive config differences nvram:startup-config system:running-config
```

Mong đợi: không có dòng khác biệt nào, ngoại trừ các dòng bộ đếm hoặc thời gian. Nếu thấy SVI còn `shutdown` thì `no shutdown`. Nếu dây còn suspend thì Resume. Không `write memory`.

Tắt các node đã bật cho demo rồi báo nhóm đã rời Final.

## Câu hỏi dễ gặp

| Câu hỏi | Trả lời ngắn |
|---|---|
| Sao dùng HSRP cho IPv4 mà VRRPv3 cho IPv6? | D11: HSRPv2 cho IPv4 vì quen với Cisco và có preempt delay. IPv6 dùng VRRPv3 theo chuẩn mở. Cả hai đều bị cùng lỗi MAC ảo trên IOSvL2, đã thử thay HSRPv2 cho IPv6 mà không khác |
| Sao native VLAN là 999? | Tránh VLAN hopping bằng double tagging. VLAN 999 không mang lưu lượng và không có trong danh sách allowed |
| Cổng thừa xử lý thế nào? | 111 cổng đưa vào VLAN 999 và shutdown |
| Quản trị switch bằng gì? | Chỉ SSHv2, đã tắt Telnet và HTTP, còn HTTPS. SNMPv3 chưa cấu hình |
| Root bridge đặt ở đâu? | DIST01 priority 24576, DIST02 28672 làm root dự phòng, trùng với HSRP Active để đường L2 và L3 cùng đi qua DIST01 |
