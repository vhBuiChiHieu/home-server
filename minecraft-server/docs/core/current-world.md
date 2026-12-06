# World hiện hành

Owner chốt world này ngày 2026-12-06.

- World: `runtime/world`, Minecraft Java/Paper 26.3 build 273.
- Kiểu tạo: `minecraft:normal`; seed `-4438388445267313709`; sinh công trình bật.
- Overworld, Nether và End nằm trong `runtime/world/dimensions/minecraft/`; dữ liệu nhân vật, advancements và stats nằm trong `runtime/world/players/`.
- Survival/Normal, tối đa 6 người; view distance 8, simulation distance 6.
- Đồng hồ Overworld `rate=0.6`, chu kỳ khoảng 33 phút 20 giây.
- Whitelist: `01Komori`, `Littlecuong`. Chỉ `01Komori` quản lý SharedSpawn trong game; trạng thái và điểm đặt xem bằng `/sharedspawn status`.
- Các backup HDD hiện giữ cho seed này; backup mỗi 3 giờ, giữ 7 ngày theo [đặc tả vận hành](runtime-and-backup.md).

Bằng chứng hiện hành nằm tại `verification/current-world/` và [VERIFICATION.md](../../VERIFICATION.md). Không tự thay seed, reset hoặc restore world; những thao tác đó vẫn cần owner yêu cầu.

Khi được yêu cầu bắt đầu một ván khác: thông báo người chơi, dừng sạch, backup offline và xác minh trước khi thao tác. Kiểm tra đúng đường dẫn tuyệt đối, reset toàn bộ thư mục world khi đã dừng, giữ cấu hình/quyền theo yêu cầu; đặt lại điểm SharedSpawn và áp dụng lại đồng hồ 0.6 sau khi world được tạo. Không sửa trực tiếp world đang chạy.
