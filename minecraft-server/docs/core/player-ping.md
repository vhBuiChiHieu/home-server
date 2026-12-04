# Ping của người chơi

Owner yêu cầu ngày 2026-12-04: người chơi tự xem độ trễ bằng `/ping`.

## Plugin và hành vi

- **JustAPing 1.0.0**, bản phát hành Modrinth `1.0.0-26.3`, tương thích Paper 26.3. Nguồn và checksum được pin trong `plugin-releases.json`; không tự nâng plugin.
- Chỉ cài phía server: `runtime/plugins/just-a-ping-public-1.0-Paper-26.3.jar`. Người chơi không cần cài mod hoặc có OP.
- Gõ `/ping` trong chat để xem ping của chính mình bằng ms, phản hồi riêng cho người gõ. Số này là ước lượng kết nối của Paper và có thể cần thời gian cập nhật sau khi vừa vào server. Đi qua Playit thì bao gồm đường truyền qua tunnel.
- Console không có nhân vật nên trả `Ping: Not Found`; đây không phải lỗi tải plugin.
- Không có config, database, dependency, tác vụ định kỳ hoặc gọi mạng trong mã JAR đã kiểm tra. Không đổi gameplay, danh sách Tab hoặc quyền quản trị.

## Cài và gỡ

Tải đúng URL trong manifest vào staging, kiểm tra kích thước và SHA-512 trước khi cài. Backup trước thay đổi, báo người đang chơi, dừng sạch `vhbchieu-minecraft.service`, đặt JAR vào `runtime/plugins/`, rồi bật lại. Không dùng `/reload` hoặc công cụ hot-load plugin. Giữ thư mục plugins writable bởi `vhbmc` để Paper quản lý cache; JAR gốc đặt root:root, mode 0644.

Kiểm tra log `Enabling JustAPing`, `Done`, console `plugins`, status/ping LAN và qua tunnel. Kiểm tra trong game bằng tài khoản không OP: `/ping` phải trả giá trị ms. Để gỡ, dừng Minecraft, chuyển JAR ra ngoài thư mục plugins rồi bật lại; không xóa world.

Backup hiện copy toàn bộ runtime, gồm JAR plugin và cache; plugin này không ghi dữ liệu riêng nên không cần đổi quy trình snapshot. Không thêm bước tự tải plugin vào flow start/deploy.

Nguồn: [trang tác giả trên Modrinth](https://modrinth.com/plugin/just-a-ping), [cài plugin Paper](https://docs.papermc.io/paper/adding-plugins/), [Player.getPing](https://jd.papermc.io/paper/26.3/org/bukkit/entity/Player.html#getPing()).
