# Kiểm tra ngày 2026-12-04

Kết quả lúc khoảng 21:35 (UTC+7): **VHBchieu Server đang chạy và truy cập được qua LAN**.

## Khởi động và LAN

- Paper 26.3 build 273 STABLE, jar tải từ PaperMC và xác minh SHA-256 `2279e4e07120679c8847eee24565b37494b8189b7fd9f33767a3757f2f041364`.
- Log khởi động `Done`; Java 25, heap 2–4 GiB; service enabled, active, Result=success, Restart=on-failure.
- Dừng bằng service thành công, JVM exit 0 và lưu chunk sạch; bật lại world hiện có thành công.
- Status/ping bằng giao thức Minecraft từ Windows sang `192.168.1.245:25565` thành công sau khi khởi động lại. Phản hồi tên `VHBchieu Server`, phiên bản `Paper 26.3`, max players 6.
- TPS khi không có người chơi: 20.0 (1m/5m/15m). Chưa có phiên đăng nhập bằng client thật và chưa thử tải 3–6 người. Số TPS này không phải bằng chứng hiệu năng khi đủ người.
- RCON, query và management server tắt. Không thay đổi router hoặc mở cổng Internet. Whitelist tắt, online-mode bật theo yêu cầu owner.
- Sleep/suspend/hibernate/hybrid-sleep target đã mask để host không ngủ. Chưa reboot host để thử; boot enable và unit config đã kiểm tra.

## Backup theo giờ sang HDD

- HDD đã xác minh đúng UUID; service backup Result=success. Timer enabled, lịch kế tiếp `2026-12-04 22:00:00 +07`, sau đó mỗi đầu giờ; giữ 7 ngày.
- Online backup: xác nhận save-off → save-all flush → rsync → save-on; archive tạo thành công, đọc kiểm tra toàn bộ dữ liệu và ghi checksum. Thời gian backup world ban đầu khoảng 4 giây, thời gian tắt autosave dưới 1 giây; thời gian sẽ tăng khi world lớn.
- Offline backup chạy thành công mà không tự bật Minecraft lên.
- Thử lỗi rsync có kiểm soát bằng `scripts/verify-backup-recovery.py`: autosave tự bật lại, không publish archive lỗi, không để lại staging mới.
- Bản online sau cùng: `/mnt/data/minecraft-server/backups/vhbchieu-20261204T143404.520713Z.tar.gz`, 56,109,121 byte, SHA-256 `d3ad6a2e5a62298eeedad8b0066e6dbca29d59fc7596f58b315457b8a118f56a`.

## Khôi phục thử

- Giải nén backup HDD `vhbchieu-20261204T143220.131584Z.tar.gz`, xác minh SHA-256 `36f484bf4bb81450cc3695a7377e0bee32498aef873c0a58d3efa5e6c0296d66`.
- Xác minh dữ liệu Overworld/Nether/End trong layout thực tế Paper 26.3, boot jar/world từ bản backup riêng tại `127.0.0.1:25566`.
- Log Done và status/ping thành công. Bản thử đã dừng; chỉ production 25565 còn lắng nghe.
- Bằng chứng trên host: `/srv/minecraft-server/verification/restore-20261204T213314/result.json`; script lặp lại: `scripts/restore-check.py` (chạy root).

## Kiểm tra file quản lý

- Python compileall, Bash syntax, PowerShell parser: đạt.
- systemd-analyze verify các unit dự án: đạt. Có cảnh báo CPUAccounting từ unit xfs có sẵn của Ubuntu, không thuộc dự án này.
- Không commit hoặc sửa thay đổi có sẵn của skill home-server.
