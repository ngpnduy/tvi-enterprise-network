# Design — Người 1 điều phối

`ip-plan.csv` và `link-map.csv` (design-v1 DRAFT) được sinh bởi `tools/gen_design.py`; sơ đồ sinh bởi `tools/gen_diagram.py`. Không sửa tay CSV: sửa script rồi chạy `python3 design/tools/gen_design.py && python3 design/tools/gen_diagram.py`. Đọc `design-v1.md` (quy tắc) và `requirements.md` (requirement matrix). Người 4 điền access policy. Trạng thái ban đầu DRAFT, chỉ chuyển APPROVED sau review.

- `diagrams/`: file `.drawio` và ảnh export của topology logic/vật lý.
- Inventory chuẩn duy nhất: `../automation/inventory.yaml` do Người 5 quản lý.
- Không tự suy IP từ VLAN; đối chiếu `task_assignment.md` trước khi cấu hình.
