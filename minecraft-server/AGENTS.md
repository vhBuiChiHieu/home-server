# VHBchieu Server

Phạm vi: toàn bộ thư mục `minecraft-server/`. Đây là server Minecraft Java sinh tồn riêng cho 3–6 người, có LAN và triển khai truy cập Internet qua Playit.gg theo yêu cầu owner.

- Đọc [đặc tả vận hành và backup](docs/core/runtime-and-backup.md) trước khi sửa flow khởi động, lưu world, backup hoặc restore. Đồng bộ tài liệu khi thay đổi cốt lõi.
- Bản quản lý Windows: `C:\Users\Admin\Desktop\home-server\minecraft-server`. Mọi script, cấu hình mẫu, tài liệu và bằng chứng kiểm tra của dự án đặt trong thư mục này.
- Bản triển khai Ubuntu: `/srv/minecraft-server`, runtime trên SSD tại `runtime/`; HDD backup tại `/mnt/data/minecraft-server/backups`. Unit systemd được cài tại `/etc/systemd/system` từ bản gốc trong `systemd/`.
- SSH theo skill home-server qua `./ssh.ps1 '<lệnh>'`; mặc định `vhbchieu@192.168.1.245`, BatchMode, timeout 10s, StrictHostKeyChecking=yes, HostKeyAlias=192.168.1.246. Ghi đè từng lần bằng `-Target`/`-Option @{...}`; `manage.ps1` dùng chung wrapper. Xem [SSH từ Windows](docs/core/windows-ssh.md); dùng `sudo -n`, không đọc private key.
- User dịch vụ `vhbmc` không có shell đăng nhập/sudo; code và unit do root sở hữu, chỉ runtime và backup được ghi bởi dịch vụ.
- Paper được pin trong `paper-release.json`, chỉ lấy nguồn chính thức và xác minh SHA-256. Không tự cập nhật, không tự đổi phiên bản world.
- Owner đã chấp nhận Minecraft EULA ngày 2026-12-04 trong chat. Giữ `online-mode=true`. Whitelist đã bật ngày 2026-12-04 theo yêu cầu owner, hiện có `Littlecuong`, `01Komori`; chỉ thêm người chơi khác khi được yêu cầu. Quản lý danh sách bằng console `whitelist`, không ghi đè `runtime/whitelist.json` khi server đang chạy.
- Cấu hình ban đầu: tối đa 6 người, heap 2–4 GiB, view distance 8, simulation distance 6, Survival/Normal. Không cài modpack hoặc plugin nếu chưa được yêu cầu.
- Owner yêu cầu `/ping` ngày 2026-12-04: cài JustAPing đúng bản pin trong `plugin-releases.json`, mọi người chơi dùng được, không cần OP. Xem [đặc tả ping người chơi](docs/core/player-ping.md); không tự thêm/nâng plugin khác.
- Owner yêu cầu QoL ngày 2026-12-05: Chestsort+ 0.7.0 và GSit 3.8.0, pin trong `plugin-releases.json`. Sắp xếp thủ công theo người chơi; GSit chỉ ngồi/nằm, tắt crawl/player stacking và tác động nghỉ ngơi/bỏ qua đêm. Xem [đặc tả QoL sinh tồn](docs/core/survival-qol.md); giữ cấu hình và quyền non-OP theo mẫu, không tự thêm/nâng plugin.
- Owner yêu cầu SharedSpawn 1.0.0 ngày 2026-12-06: `/sharedspawn set|on|off|status`, chỉ `01Komori` được quản lý trong game theo UUID, không bypass bằng OP; console cục bộ được quản lý. Khi bật, ép điểm chung cho hồi sinh do chết, giữ điểm giường/neo cá nhân; ban đầu tắt/chưa đặt điểm. Source tại `plugins/sharedspawn/`, pin trong `plugin-releases.json`. Xem [đặc tả hồi sinh chung](docs/core/shared-spawn.md).
- Đồng hồ Overworld đặt `rate=0.6`: một chu kỳ đủ ngày và đêm khoảng 33 phút 20 giây, tốc độ mô phỏng giữ nguyên. Xem [đặc tả chu kỳ ngày và đêm](docs/core/day-night-cycle.md); chỉ đổi khi owner yêu cầu.
- World hiện hành được owner chốt ngày 2026-12-06: Normal, seed `-4438388445267313709`, giữ whitelist/plugin/quyền và đồng hồ 0.6. Xem [đặc tả world hiện hành](docs/core/current-world.md); reset hoặc restore vẫn cần owner yêu cầu.
- Không mở cổng router, RCON, quản lý web hay public Internet khi chưa được yêu cầu. Server bind IP LAN hiện tại; nếu DHCP đổi IP phải đồng bộ `runtime/server.properties` và cấu hình mẫu.
- Owner yêu cầu Playit.gg ngày 2026-12-04; agent chạy qua `playit.service`, origin Minecraft phải là `192.168.1.245:25565`. Xem [đặc tả truy cập Internet](docs/core/public-access.md) để ghép tài khoản, kiểm tra tunnel và ngừng public. Không lưu secret vào repo.
- Backup mỗi 3 giờ vào 00:00, 03:00, 06:00, 09:00, 12:00, 15:00, 18:00, 21:00 theo giờ Việt Nam, giữ 7 ngày. Xác nhận đúng UUID HDD, save-off + save-all flush, rsync staging sang HDD, luôn save-on rồi mới nén/kiểm tra/hash/đổi tên atomic. Không xóa bản cũ trước khi có bản mới thành công.
- Không sửa world đang chạy, không xóa/reset world, không restore đè dữ liệu hay nâng/hạ phiên bản khi chưa được yêu cầu. Restore thử phải dùng thư mục tách biệt và cổng loopback khác.
- Kiểm tra phù hợp sau thay đổi: syntax/unit verify, startup log `Done`, Minecraft status/ping từ LAN, dừng/khởi động sạch, backup chạy thật và xác minh archive. Không kết luận đã thử 6 người nếu chưa có phiên chơi thực.
- Tận dụng CodeGraph trước khi đọc/locate code nếu repo đã được index. Context7 cho API/CLI/library docs; không tự index dự án.
