# Điểm hồi sinh chung

Owner yêu cầu ngày 2026-12-06: chế độ ép mọi người hồi sinh chung sau khi chết, có đặt điểm và bật/tắt. Plugin tự viết **SharedSpawn 1.0.0**, source tại `plugins/sharedspawn/`, pin artifact trong `plugin-releases.json`. Không cần mod client hoặc permission manager.

## Lệnh và quyền quản lý

Chỉ **01Komori**, UUID `683251d0-0dd1-498d-a434-02cc557861a2`, được dùng các lệnh trong game. Đối chiếu UUID đã xác thực bởi server online-mode; độc lập whitelist vào server. OP/permission wildcard không bỏ qua được allowlist. Command block bị từ chối; console cục bộ được dùng `on`, `off`, `status`, không dùng `set` vì không có vị trí người chơi.

| Lệnh | Hành vi |
| --- | --- |
| `/sharedspawn set` | Lưu tâm block đang đứng và hướng nhìn; giữ nguyên trạng thái bật/tắt. |
| `/sharedspawn on` | Bật sau khi đã có điểm hợp lệ, an toàn. |
| `/sharedspawn off` | Tắt, giữ điểm đã đặt để lần sau bật lại. |
| `/sharedspawn status` | Xem trạng thái và tọa độ/world. |

Trạng thái cài ban đầu **tắt, chưa có điểm**. 01Komori đứng trên block đầy tại vị trí muốn dùng, hai block phía trên trống, rồi chạy `set` và `on`. Không tự lấy vị trí người chơi hoặc đổi spawn khi triển khai.

Tất cả subcommand và tab completion đều kiểm tra allowlist. Muốn sửa danh sách quản lý: dừng sạch server, sửa `allowed-managers` bằng UUID trong `runtime/plugins/SharedSpawn/config.yml`, rồi bật lại. Không có lệnh trong game để cấp quyền quản lý. Không ghi đè config đang chạy vì lệnh tiếp theo có thể lưu lại trạng thái cũ.

## Hồi sinh và lưu trạng thái

- Khi bật, handler `PlayerRespawnEvent` ở priority HIGHEST chỉ thay vị trí của sự kiện có reason `DEATH`, kể cả người chết có giường/neo hoặc không có quyền quản lý. Không can thiệp thoát cổng End hoặc sự kiện reason `PLUGIN`.
- Không gọi setter điểm hồi sinh cá nhân, không sửa world spawn, gamerule, inventory, XP hoặc điểm giường/neo. Khi tắt, vanilla tự chọn giường/neo hợp lệ hoặc world spawn như bình thường.
- Điểm đích được nhận diện bằng UUID world, không chọn nhầm world trùng tên. Kiểm tra world đã load, trong chiều cao/world border, chunk đã có, nền không nguy hiểm có mặt phẳng đỡ đủ người và hai block trên trống khi `set`, `on` và hồi sinh. Nếu điểm bị phá/chắn hoặc world không sẵn sàng, giữ vị trí hồi sinh bình thường và log cảnh báo tối đa một lần/phút; trạng thái vẫn bật để điểm hoạt động lại sau khi sửa. Kiểm tra này không bảo vệ người chơi khỏi mob hoặc thay đổi môi trường sau khi hồi sinh.
- Lưu allowlist, điểm và enabled trong một YAML; ghi file tạm cùng filesystem, flush rồi atomic rename. Chỉ cập nhật RAM sau khi ghi thành công; lỗi ghi báo thất bại và giữ trạng thái cũ. YAML/UUID/điểm không hợp lệ khi boot khiến plugin disable và ghi lỗi, không âm thầm reset cấu hình.
- YAML được backup cùng runtime. File đơn được thay atomic nên rsync nhận một phiên bản file đầy đủ; không có database hoặc task định kỳ. Không thay flow backup. Source giữ trong repo; archive hiện chứa JAR/config và manifest, không chứa toàn bộ thư mục source plugin.

## Build, triển khai, kiểm tra, hoàn tác

Build trên Ubuntu với JDK 25 và đúng dependency đã có trong runtime: `bash plugins/sharedspawn/build.sh /srv/minecraft-server/runtime`. Không tải dependency, không tự nâng Paper. JAR có timestamp cố định để build lại cùng source/API cho cùng SHA-256. Test standalone chạy tự động sau compile; không đóng gói test vào plugin.

Backup trước thay đổi, thông báo người đang chơi, dừng sạch service rồi cài JAR root:root 0644 vào runtime/plugins. Thư mục dữ liệu/config do vhbmc ghi. Backup offline sau cài, rồi bật lại. Không `/reload` hoặc hot-load. Kiểm tra `Enabling SharedSpawn`, `Ready`, `Done`, console `sharedspawn status`, LAN và tunnel.

`verification/sharedspawn-20261206/` giữ kết quả build và kiểm thử hành vi với API Paper triển khai. Các kiểm thử gồm tài khoản được phép và OP bị từ chối, command block bị từ chối, override cả bed/anchor, không can thiệp End, trạng thái qua restart, điểm bị chắn/mất nền/mất world, lỗi ghi file và cấu hình hỏng. Bằng chứng runtime hiện hành nằm tại `verification/current-world/`. Đây là test qua API/proxy và smoke test server; không thay thế thử chết/hồi sinh bằng client thật. Không giết người chơi để kiểm thử.

Hoàn tác: dừng service, chuyển `SharedSpawn-1.0.0.jar` ra ngoài plugins, giữ config/dữ liệu để có thể cài lại, bật server. Điểm hồi sinh cá nhân không cần khôi phục vì plugin không sửa chúng.

Tham khảo: [Paper PlayerRespawnEvent](https://jd.papermc.io/paper/26.3/org/bukkit/event/player/PlayerRespawnEvent.html), [RespawnReason](https://jd.papermc.io/paper/26.3/org/bukkit/event/player/PlayerRespawnEvent.RespawnReason.html), [plugin.yml](https://docs.papermc.io/paper/dev/plugin-yml/).
