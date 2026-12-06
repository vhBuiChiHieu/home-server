# Kiểm tra world hiện hành

World được owner chốt ngày 2026-12-06: `minecraft:normal`, seed `-4438388445267313709`, Paper 26.3 build 273. Đặc tả tại [docs/core/current-world.md](docs/core/current-world.md).

## Runtime và kết nối

- Server đang chạy; không dừng hoặc restart trong quá trình dọn dữ liệu.
- Metadata cả ba chiều dùng seed hiện hành; Overworld dùng noise settings và biome preset `minecraft:overworld`.
- Survival/Normal, whitelist `01Komori` và `Littlecuong`, tối đa 6 người. Đồng hồ Overworld `rate=0.6`.
- Status/ping Minecraft protocol 777 qua LAN và Playit thành công. Bằng chứng: `verification/current-world/world.json`, `console.log`, `lan-status.json`, `public-status.json`.
- Kiểm tra này không thay thế thử chơi nhiều người hoặc thử chết/hồi sinh bằng client thật.

## Backup

- HDD được xác minh UUID `9d2ede65-7654-44fe-9ad8-60c94b3d7ac7`; backup timer active, lịch mỗi 3 giờ, retention 7 ngày.
- Hai archive hiện giữ thuộc seed hiện hành. Bản lúc 20:01 UTC+7: `vhbchieu-20261206T130111.486147Z.tar.gz`, 64.531.093 byte, SHA-256 `18ed22531c485f06b59b25d7087ffe424733adf357b7d991f44712de37c66df1`.
- Đã xác minh checksum và đọc toàn bộ nội dung archive; backup hoàn tất, autosave đã bật lại. Chi tiết archive tại `verification/current-world/backups.json`.

## Plugin

- SharedSpawn 1.0.0: 35 assertion hành vi với API Paper, không gọi setter điểm hồi sinh cá nhân, build lặp lại có cùng hash. Kết quả và log tại `verification/sharedspawn-20261206/`; lỗi ghi file trong log là kiểm thử lỗi có chủ đích.
- Chestsort+ 0.7.0 và GSit 3.8.0: 15 assertion quyền non-OP; mã kiểm tra và kết quả tại `verification/qol-20261205/`.
- Phiên bản và hash plugin pin tại `plugin-releases.json`. Không cài thêm hoặc nâng plugin trong thao tác này.
