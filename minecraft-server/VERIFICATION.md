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

## Cài Playit.gg lúc 22:08 (UTC+7)

- Kho apt chính thức có `signed-by` riêng; cài mới duy nhất gói `playit 2.1.0-1`, không nâng gói khác. Unit `playit.service` enabled/active, user `playit`, daemon báo phiên bản 2.1.0. Owner đã ghép agent; secret lưu mode 0600, owner playit:playit.
- `needrestart` do apt gọi đã tự restart Minecraft. Log xác nhận lưu các chiều, dừng thành công, khởi động lại `Done (11.693s)` lúc 22:08:15. Khi cài gói lần sau dùng `NEEDRESTART_MODE=l` để tránh restart dịch vụ ngoài lịch dự kiến.
- Sau restart: Minecraft status/ping từ Windows thành công, Paper 26.3, 0/6 người; TPS 20/20/20; whitelist vẫn có đúng `Littlecuong`.
- Tunnel `VHBchieu Minecraft` bật với tuyến Automatic Free, origin 192.168.1.245:25565, PROXY protocol None. DNS SRV của `dismissed-pasadena.tun.ply.gg` trỏ tới port 37875.
- Status/ping từ Windows qua hostname công khai và port SRV, protocol 777: thành công, đúng `VHBchieu Server`, Paper 26.3, 0/6 người, ping 297 ms. Probe protocol -1 bị timeout; script query-status nhận thêm protocol tùy chọn để kiểm tra tunnel đúng phiên bản. Chưa có phiên chơi từ mạng ngoài riêng biệt.
- Restart riêng Playit lúc 22:13:06: daemon giữ secret và nạp lại 1 tunnel. Probe ngay sau restart timeout, sau vài chục giây status/ping qua hostname thành công từ Windows (250–281 ms) và Ubuntu (290.89 ms). Minecraft không restart trong bước này, LAN/TPS vẫn bình thường. Không dùng IP công khai thay hostname: probe bằng IP bị reset.

## Lệnh /ping lúc 22:22 (UTC+7)

- Cài JustAPing 1.0.0, release dành riêng Paper 26.3 từ Modrinth, 2687 byte. Xác minh SHA-512 từ metadata nhà phát hành và SHA-256 `f805908703320f82afe23604991814a13398691d91b581955c8a6c4124eccf83`; pin trong `plugin-releases.json`.
- Kiểm tra toàn bộ bytecode (2 class): đăng ký `/ping`, lấy `Player.getPing`, gửi riêng người gõ; không ghi dữ liệu hay mở kết nối mạng. `BasicCommand` trong Paper API thực tế mặc định permission=null và canUse=true nên không cần OP.
- Backup trước cài thành công lúc 22:21:46. Đã thông báo restart trước 60 giây trong game; lúc dừng không có người chơi. Dừng sạch, đặt JAR rồi bật lại; `Enabling JustAPing v1.0.0`, `Done (11.197s)` lúc 22:22:19. Không dùng reload.
- Console `plugins` có 1 Paper plugin JustAPing; `ping` được xử lý và trả `Ping: Not Found` đúng nhánh console. Không có người online sau restart nên chưa thử phản hồi `/ping` bằng client thật.
- Status/ping LAN và Playit đều thành công sau khi cài (tunnel 250 ms), đúng Paper 26.3 và 0/6 người.
- Backup sau cài: `vhbchieu-20261204T152244.585502Z.tar.gz`, SHA-256 `2c1fa69d03e8cc7c710797fd4088810cd356c935274b22cea063ede61a9a509b`; autosave đã bật lại. Xác minh checksum archive và JAR gốc bên trong khớp manifest.

## QoL Chestsort+ và GSit ngày 2026-12-05, 19:21 UTC+7

- Trước cài server đã inactive từ 15:15. Owner yêu cầu giữ tắt sau kiểm tra. Đã chạy thử rồi dừng sạch, trạng thái cuối inactive, Result=success, exit 0.
- Cài Chestsort+ 0.7.0 (83062 byte) và GSit 3.8.0 (878711 byte); SHA-512 từ Modrinth và SHA-256 đều khớp trên Windows, Ubuntu và JAR trong archive. Không thay Paper hoặc JustAPing.
- Backup trước: `vhbchieu-20261205T121433.447740Z.tar.gz`, SHA-256 `85d1a2562427a9121776464bdf4224053c0bcea6a67dac563451256fbdc5b046`.
- Sau clean restart: Enabling cả hai plugin, GSit successfully enabled, Done (12.454s) lúc 19:20:29; lần khởi động cuối không có WARN/ERROR. Console plugins có đủ ba plugin, chestsort version=0.7.0. Lần đầu gửi lệnh sát startup có lỗi context; kiểm tra lại sau khi sẵn sàng và clean restart đều thành công.
- Status/ping LAN và Playit đều đạt; tunnel 265 ms. TPS không người 20/20/20. Chưa thử client thật hoặc tải 3–6 người.
- Chestsort lưu tùy chọn từng người, mặc định đều tắt: cần `/chestsort` bật Chestsort, chọn Shift + Left Click, giữ Auto OFF. Chỉ sắp xếp vùng được bấm; không có khóa cứng hotbar. Không sửa player data.
- GSit chỉ ngồi/nằm; tắt PlayerSit, crawl triggers, lay-rest, lay-night-skip; đứng dậy khi bị đánh. Mẫu config khớp byte với runtime sau restart.
- `verification/qol-20261205/PermissionCheck.java` chạy độc lập bằng API và NormalPaperPermissionManager đúng bản triển khai: 15 assertion non-OP đạt. Không cài nó thành plugin.
- ops.json vẫn rỗng, whitelist giữ Littlecuong và 01Komori. Không cấp OP hoặc cài plugin thứ ba.
- Backup script bổ sung copy plugin-releases.json nếu có; Python compile đạt. Backup sau cài lúc server đã dừng: `vhbchieu-20261205T122135.426427Z.tar.gz`, 56653531 byte, SHA-256 `7d01bfab8046e08d1baa554589e72627c28be66699c656b48e1bc3bdf1ad953c`. Đã kiểm tra checksum archive, manifest, cả ba JAR và hai config plugin/permissions bên trong; was_running=false.
- Bằng chứng: `verification/qol-20261205/result.json`; hướng dẫn: `docs/core/survival-qol.md`. Đã đồng bộ manifest, mẫu cấu hình, tài liệu và script backup sang Ubuntu.

## Đổi lịch backup mỗi 3 giờ — 2026-12-05

- Theo yêu cầu owner, đổi timer sang `OnCalendar=*-*-* 00/3:00:00`, giữ `Persistent=true` và retention 7 ngày; đồng bộ source timer, README, AGENTS và đặc tả vận hành lên Ubuntu.
- `systemd-analyze calendar --iterations=4` xác nhận các mốc tiếp theo 00:00, 03:00, 06:00, 09:00 ngày 2026-12-06 UTC+7. Unit verify đạt; chỉ có cảnh báo CPUAccounting từ unit xfs hệ thống, không thuộc Minecraft.
- Đã daemon-reload và restart riêng backup timer; timer enabled/active, lịch tiếp theo `2026-12-06 00:00:00 +07`. SHA-256 source timer và unit cài đặt cùng là `6f0f1e4b8882448b1702c02b2cca227cda7ba7550cb9b0961e85b809ce6d9d01`.
- Minecraft tiếp tục active, MainPID=41001 và thời điểm khởi động `2026-12-05 19:29:54 +07` không đổi. Không chạy thêm backup thủ công hoặc restart Minecraft cho thay đổi lịch.
- Kiểm tra danh sách thành phần archive `vhbchieu-20261205T150000.881403Z.tar.gz`: file nén 60,628,367 byte, tổng nội dung trước nén 72,726,904 byte; Paper JAR 55,322,066 byte, world 15,632,813 byte, plugins 1,724,732 byte, cấu hình/source/manifest còn lại 47,293 byte. Số liệu trước nén không phải dung lượng nén riêng của từng thành phần.
