# N5-Step9-Demo — bàn giao sandbox

Đã tạo project **`N5-Step9-Demo`**, UUID `650ef60e-ddb2-49e8-b1c7-691193479e1f`, trên GNS3 **2.2.61**, remote **`100.119.42.5:80`** qua Tailscale. Project được để **đóng**, auto-open/auto-start tắt; host chưa boot guest hoặc chạy test VLAN/AAA.

- Đúng 5 node: HQ-DIST01/02, HQ-ACC01/02 và MGMT-CLOUD; giữ 8 link HQ từ archive T12/T09 lúc 20:02.
- MGMT-CLOUD nối HQ-ACC01 Gi2/0; đường VLAN 99 tới HQ-ACC02 giữ nguyên topology nguồn.
- Startup và native NVRAM 4/4 switch khớp archive nguồn. Có baseline riêng để phục hồi.
- N2-dev và hai bản T14 được đối chiếu 32 file saved-state mỗi project: hash trước/sau không đổi trong lượt tạo demo.

[Manifest và checksum](../tests/evidence/host/N5-Step9-Demo-2026-12-19.json). Demo không chứa HN; không lấy trạng thái sửa RSA thủ công trên T14 làm dữ liệu nguồn.

## Mở và khôi phục

1. Điều phối đóng các bản có IP/MAC trùng trước khi bật demo. Chỉ bật 4 switch HQ + Cloud; kiểm tra RAM trước. Console lấy qua GUI sau khi mở, không dùng port của project khác.
2. N5 chỉ test VLAN/local AAA trên **TVI-HQ-ACC02**, giữ console và phương án local fallback. Payload AAA chung của repo không được tự chuyển sang approved vì đây là sandbox.
3. Baseline riêng: `lab/runtime/n5-step9-demo-20261219T164640Z/N5-Step9-Demo-baseline-private.gns3project`, không chứa base image. Hash/CRC và payload tải có đăng nhập đã được kiểm tra.
4. Nếu test gây mất truy cập, dùng console để rollback phần thay đổi; nếu cần reset toàn bộ thì đóng demo và import baseline thành UUID/project demo mới. Giữ bản gốc/T14 nguyên trạng, chỉ bật một bản có địa chỉ trùng.

Tải baseline từ Mac bằng tài khoản GNS3 đã cấp, curl hỏi password:

```bash
curl --fail --user GNS3_USERNAME --output N5-Step9-Demo-baseline-private.gns3project \
  'http://100.119.42.5:80/v2/projects/650ef60e-ddb2-49e8-b1c7-691193479e1f/files/demo-artifacts/N5-Step9-Demo-baseline-private.gns3project'
```

Archive chứa cấu hình/NVRAM thật, giữ riêng trong nhóm; không đưa lên Git. Chưa thực hiện lượt phục hồi sau lỗi AAA hoặc test SSH trên demo mới; đây là kết quả chuẩn bị offline theo yêu cầu để project đóng.
