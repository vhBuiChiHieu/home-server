# Chu kỳ ngày và đêm

Owner chọn hệ số đồng hồ Overworld `0.6` ngày 2026-12-04. Một chu kỳ đủ ngày và đêm dài khoảng **33 phút 20 giây** ở 20 TPS (mặc định 20 phút). Ban ngày và ban đêm đều kéo dài theo cùng tỷ lệ.

Paper 26.3 hỗ trợ lệnh Minecraft gốc, không cần plugin hoặc datapack:

```powershell
.\manage.ps1 console 'time of minecraft:overworld rate 0.6'
```

Lệnh chỉ chỉnh đồng hồ `minecraft:overworld` và các timeline phụ thuộc nó; tốc độ tick mô phỏng, di chuyển, nung đồ và redstone vẫn bình thường. Lịch sinh hoạt dân làng và chu kỳ mặt trăng đi theo đồng hồ này. Không dùng `tick rate` hoặc `random_tick_speed` để điều chỉnh độ dài ngày.

Thiết lập áp dụng ngay, lưu cùng world khi server lưu dữ liệu; không phải khóa trong `server.properties`. Trên deployment này, giá trị nằm trong `runtime/world/dimensions/minecraft/overworld/data/minecraft/world_clocks.dat`, mục `data.minecraft:overworld.rate`. Không chỉnh trực tiếp file world khi server đang chạy. Có thể xác minh bằng hai lần `time of minecraft:overworld query time`: đồng hồ tiến khoảng 12 tick mỗi giây thực khi server đạt 20 TPS. Ngủ qua đêm vẫn làm nhảy thời gian.

Để trở về chu kỳ mặc định khi được yêu cầu:

```powershell
.\manage.ps1 console 'time of minecraft:overworld rate 1'
```

Nguồn: [Minecraft Java 26.1 — Changes to time](https://www.minecraft.net/en-us/article/minecraft-java-edition-26-1).
