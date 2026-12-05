# QoL sinh tồn: Chestsort+ và GSit

Owner yêu cầu cài ngày 2026-12-05, ưu tiên thao tác thủ công và giữ lối chơi sinh tồn. Cài qua skill home-server; chỉ phía server, client Java 26.3 không cần mod. Không cấp OP hoặc cài thêm plugin quản lý quyền.

## Bản pin và cấu hình

- Chestsort+ của UrAvgCode **0.7.0**, Modrinth `JDKUGnl9`.
- GSit của Gecolay **3.8.0**, Modrinth `ybfOKLzp`.
- URL, kích thước, SHA-512 nhà phát hành và SHA-256 nằm trong `plugin-releases.json`. Không tự nâng bản. Không thay Paper/JustAPing.
- Mẫu cấu hình: `config/plugins/chestsort-plus/config.yml`, `config/plugins/GSit/config.yml`, `config/permissions.yml`. Bản thực tế ở `runtime/plugins/<tên>/config.yml` và `runtime/permissions.yml`.
- `bukkit.yml` trỏ `settings.permissions-file: permissions.yml`. Node cha `vhb.qol`, default true, cấp các quyền cụ thể và từ chối các tính năng ngoài phạm vi. Custom permissions được nạp sau quyền plugin trên bản Paper pin; cần kiểm tra lại khi nâng Paper hoặc cài permission manager.

## Chestsort+: thiết lập từng người khi vào chơi

Bản 0.7.0 lưu tùy chọn trong PersistentDataContainer của người chơi, không có cấu hình mặc định toàn server cho các tùy chọn này. Khi chưa chọn, Chestsort và phím sắp xếp đều tắt; Auto Sort Chests, Auto Sort Inventory và Quick Item Transfer cũng tắt. Không sửa dữ liệu người chơi để ép thiết lập.

1. Gõ `/chestsort`.
2. Chestsort: **ON**; Sorting Keybind: **Shift + Left Click**.
3. Auto Sort Chests: **OFF**; Auto Sort Inventory: **OFF**.
4. Quick Item Transfer: **OFF** lúc đầu, có thể tự bật sau khi đã quen.
5. Bấm Done để lưu.

Để sắp xếp, tay trỏ không cầm vật phẩm, Shift + chuột trái vào **ô trống trong rương hoặc vùng túi đồ chính**. Các chồng đồ tương thích được gom và xếp theo nhóm; giữ nguyên thứ tự nhóm mặc định của tác giả. Túi chính và hotbar là hai vùng riêng. Không bấm thao tác sắp xếp vào hotbar nếu muốn giữ bố trí thanh nhanh: plugin không có tùy chọn khóa cứng hotbar trong bản này. Không tự động tìm hoặc chuyển đồ qua các rương xung quanh.

Mọi người có `chestsort.use`; không cấp `chestsort.admin`. Tùy chọn riêng của người chơi được backup cùng dữ liệu world/player; không có database riêng.

## GSit: chỉ ngồi và nằm

- `/sit`, `/lay` cho mọi người; chuột phải tay không lên ghế/cầu thang/slab/thảm để ngồi. Sneak để đứng dậy.
- Bị đánh hoặc block bên dưới bị phá sẽ đứng dậy. Không cho vị trí không an toàn.
- Tắt PlayerSit/NPC sit trong config và từ chối quyền ngồi chồng người.
- Tắt corridor-crawl, double-sneak, default-crawl-mode; từ chối cả Crawl/CrawlSneak/CrawlToggle.
- Từ chối LegsUp, BellyFlop, Spin; chỉ giữ ngồi/nằm.
- `Pose.lay-rest=false`, `Pose.lay-night-skip=false`: nằm không thay thế nghỉ trên giường, không góp phần bỏ qua đêm. Giữ nguyên hệ số đồng hồ 0.6.
- `Pose.interact=false`; tắt thông báo cập nhật GSit; không có cập nhật JAR tự động.
- GSit có YAML dưới `plugins/GSit/data/` cho tùy chọn cá nhân, được backup cùng runtime. Không coi snapshot rsync online là transaction cho YAML plugin; backup sau triển khai thực hiện lúc server đã dừng.

## Cài, kiểm tra, gỡ

Backup trước khi cài. Tải đúng hai JAR pin, xác minh SHA-512/kích thước và SHA-256 trước copy; dừng sạch service, JAR root:root 0644, thư mục plugin/config writable bởi vhbmc. Không dùng `/reload` hoặc hot-load.

Kiểm tra startup Enabling cả hai plugin và Done; console plugins/version, status/ping LAN và tunnel; dừng/khởi động sạch. `verification/qol-20261205/PermissionCheck.java` chạy như chương trình độc lập với API và permission manager của bản Paper triển khai, xác minh 15 quyền non-OP; không cài nó thành plugin. Kiểm tra này không thay thế thử tương tác bằng client thật.

Gỡ: dừng service; chuyển hai JAR ra ngoài plugins; gỡ riêng node vhb.qol nếu không còn dùng; giữ thư mục dữ liệu và backup để hoàn tác; bật lại chỉ khi owner muốn. Không thay world/version. Người dùng yêu cầu giữ server **tắt** sau kiểm tra cài đặt ngày 2026-12-05.

Nguồn: [Chestsort+](https://hangar.papermc.io/UrAvgCode/chestsort), [mã nguồn Chestsort+](https://github.com/UrAvgCode/chestsort-plus), [GSit](https://modrinth.com/plugin/gsit), [mã nguồn GSit](https://github.com/Gecolay/GSit).
