# Lượt A hiệu chỉnh đầu tiên — không đạt

Final9 QEMU, shaper200kbps, tải1/10, voice burst1500 byte. Voice nhận359/450 (loss20.222%), video186/186; voice policer có91 drop. Baseline này không đủ điều kiện chạy so sánh hoàn chỉnh, nên thư mục chỉ có A, không có B/C hoặc PASS.

Không gộp với [lượt hiệu chỉnh7 VM/1Mbps](../T10_calibrated_2026-12-21/README.md). Các thử thay đổi shaper/burst chỉ dùng trong phép đo; intended2Mbps/voice burst50000 byte đã được khôi phục sau đó.
