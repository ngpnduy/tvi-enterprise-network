# Design — Người 1 điều phối

CSV hiện chỉ có header, chưa phải IP plan hoặc policy hoàn chỉnh. Người 1 điền IP/link map; Người 4 điền access policy. Trạng thái ban đầu DRAFT, chỉ chuyển APPROVED sau review.

- `diagrams/`: file `.drawio` và ảnh export của topology logic/vật lý.
- Inventory chuẩn duy nhất: `../automation/inventory.yaml` do Người 5 quản lý.
- Không tự suy IP từ VLAN; đối chiếu `task_assignment.md` trước khi cấu hình.
