# Vận hành và backup

## Bố cục

- Windows: `C:\Users\Admin\Desktop\home-server\minecraft-server` chứa source quản lý.
- Ubuntu SSD: `/srv/minecraft-server` chứa source triển khai, `runtime/` chứa jar, config thực tế, world và log.
- HDD: `/mnt/data/minecraft-server/backups`; mount UUID `9d2ede65-7654-44fe-9ad8-60c94b3d7ac7` (ổ Toshiba 1 TB).
- System unit: `vhbchieu-minecraft.service`; timer/job: `vhbchieu-minecraft-backup.timer/.service`.

## Khởi động và truy cập

Cập nhật mã quản lý qua [luồng Git](git-deployment.md): checkout owner tách production, snapshot theo commit, backup trước áp dụng, khóa với backup khi thay source, rollback mã khi lỗi. Không chạy bootstrap `deploy.sh` cho cập nhật thường ngày; không tự thay runtime/world.

Paper 26.3 build 273 STABLE; Java 25 đã có trên host. Manifest pin SHA-256 và kích thước jar. Source chính thức: https://fill.papermc.io/v3/projects/paper/versions/26.3/builds .

User owner chấp nhận EULA https://www.minecraft.net/en-us/eula ngày 2026-12-04. Server mở TCP `192.168.1.245:25565`, tối đa 6 người, Survival/Normal. Tài khoản Minecraft hợp lệ bắt buộc; whitelist đã bật ngày 2026-12-04, hiện có `Littlecuong`, `01Komori`. Dùng console `whitelist add <tên>` rồi `whitelist list` để thêm và kiểm tra; `whitelist on` áp dụng ngay và lưu `white-list=true`, không cần restart. Không cấu hình chuyển tiếp cổng router, RCON hoặc management port.

Service chạy bằng user `vhbmc`, heap `-Xms2G -Xmx4G`, view 8/simulation 6. systemd tự chạy sau boot và restart-on-failure sau 15 giây; dừng thủ công không tự bật lại. ExecStop khóa cùng backup, gửi lệnh stop và chờ JVM thoát để lưu world; fallback SIGINT, tổng timeout systemd 600 giây. Console quản trị qua FIFO quyền 0600 trong `/run/vhbchieu-minecraft`, không mở port quản trị.

IP hiện do DHCP cấp; cần đặt DHCP reservation trên router sau này. Nếu IP đổi, sửa cả cấu hình thực tế và mẫu rồi restart. Setup mask các target sleep/suspend/hibernate/hybrid-sleep để host không ngủ khi phục vụ. Có thể hoàn tác bằng `sudo systemctl unmask sleep.target suspend.target hibernate.target hybrid-sleep.target`. Đừng ngắt điện để tắt Minecraft.

Đồng hồ Overworld được đặt hệ số `0.6`, chu kỳ đủ ngày và đêm khoảng 33 phút 20 giây. Thiết lập nằm trong dữ liệu world, được sao lưu cùng world; xem [đặc tả chu kỳ ngày và đêm](day-night-cycle.md).

Plugin [SharedSpawn](shared-spawn.md) có thể ép điểm hồi sinh chung sau khi chết; chỉ 01Komori được quản lý trong game. Ban đầu tắt/chưa đặt điểm. Allowlist, vị trí và trạng thái nằm trong YAML atomic tại runtime/plugins/SharedSpawn/config.yml, được backup cùng runtime; không sửa điểm giường/neo cá nhân và không thay flow start/backup.

Truy cập ngoài LAN dùng agent Playit.gg riêng trên cùng Ubuntu, không thay đổi flow khởi động hoặc backup Minecraft; xem [đặc tả truy cập Internet](public-access.md). Secret của agent nằm ngoài phạm vi backup Minecraft.

## Backup

Timer systemd `OnCalendar=*-*-* 00/3:00:00`, `Persistent=true`, chạy mỗi 3 giờ vào 00:00, 03:00, 06:00, 09:00, 12:00, 15:00, 18:00, 21:00 theo timezone host `Asia/Ho_Chi_Minh` (UTC+7); chạy bù một lần sau thời gian host tắt. Lịch đổi theo yêu cầu owner ngày 2026-12-05. Timer không kéo dịch vụ Minecraft đang tắt lên. Có thể backup khi Minecraft đã dừng.

1. Khóa chống chạy chồng; xác minh `/mnt/data` là mount HDD đúng UUID, kiểm tra dung lượng còn trống. Nếu sai/thiếu thì báo lỗi, không ghi nhầm vào SSD.
2. Nếu service đang chuyển trạng thái thì hủy và thử lại sau. Nếu đang chạy thì chờ log Done của lần khởi động hiện tại (tối đa 120 giây), gửi `save-off`, chờ xác nhận, gửi `save-all flush`, chờ `Saved the game`.
3. Copy runtime sang staging HDD bằng rsync (timeout 240 giây); bỏ cache, libraries, versions, log, crash reports, session.lock. Giữ world cả 3 chiều, player data, config, danh sách người chơi và jar pin. Paper 26.3 thực tế dùng `world/dimensions/minecraft/{overworld,the_nether,the_end}` và `world/players/`; không giả định 3 thư mục world kiểu bản cũ. Copy thêm source scripts/systemd, `paper-release.json` và `plugin-releases.json` nếu có.
4. Trong finally, gửi `save-on` và chờ xác nhận, kể cả khi copy thất bại. `ExecStopPost` là lớp khôi phục autosave bổ sung khi tiến trình backup bị kết thúc. Plugin [JustAPing](player-ping.md) không ghi dữ liệu riêng; JAR nằm trong runtime và được copy cùng backup. Chestsort+ lưu tùy chọn trong dữ liệu người chơi; GSit lưu thêm YAML tùy chọn cá nhân, xem [QoL sinh tồn](survival-qol.md). YAML plugin trong online backup không được bảo đảm transaction; backup sau cài thực hiện khi server đã dừng. Thêm plugin lưu database riêng thì phải đánh giá lại tính nhất quán.
5. Sau khi bật autosave mới nén gzip mức 1; đọc toàn bộ archive kiểm tra, publish qua atomic rename và ghi SHA-256. Lệnh sync hoàn tất trước khi coi job thành công.
6. Chỉ xóa archive của job này quá 7 ngày sau khi backup mới thành công. Không chạm file khác. Filename dùng UTC (`Z`); lịch timer theo timezone host.

Backup tạm ngưng ghi world khi chụp dữ liệu, người chơi vẫn có thể chơi. Không phải snapshot transaction cho plugin/database; phải mở rộng flow trước khi thêm loại đó. Nếu HDD đầy hoặc thiếu mount, xem journal job; timer sẽ thử lại ở mốc 3 giờ kế tiếp. Backup nằm trên cùng máy nên không thay thế bản offsite.

## Khôi phục

Xem README. Luôn xác minh checksum, dừng service, giữ nguyên runtime hiện tại bằng cách đổi tên để rollback rồi mới giải nén/copy bản chọn. Không giải nén đè world đang chạy. Khởi động bằng đúng jar/Java của bản backup, không hạ phiên bản world.

Chạy restore drill trong thư mục tách biệt, `server-ip=127.0.0.1`, cổng 25566, heap tối đa 2 GiB, không whitelist thay đổi bản chính. Đợi log Done/status rồi dừng sạch; không thay đổi production khi drill.

Định danh và quy tắc quản lý world đang phục vụ nằm trong [đặc tả world hiện hành](current-world.md). Reset để bắt đầu ván khác chỉ làm khi owner yêu cầu; backup offline trước khi thao tác, reset điểm SharedSpawn và áp dụng lại hệ số đồng hồ.
