# VHBchieu Server

Minecraft Java Edition **26.3**, Paper build **273** stable, Survival/Normal, tối đa **6 người**.

Chu kỳ đủ ngày và đêm khoảng **33 phút 20 giây**, đồng hồ Overworld chạy ở hệ số `0.6`; tốc độ mô phỏng giữ nguyên. Xem [thiết lập thời gian](docs/core/day-night-cycle.md).

## Vào chơi trong LAN

1. Máy chơi kết nối cùng mạng nhà (không dùng guest Wi-Fi có client isolation).
2. Mở Minecraft **Java Edition 26.3** bằng tài khoản hợp lệ.
3. Multiplayer → Add Server: tên `VHBchieu Server`, địa chỉ `192.168.1.245:25565`.
4. Chọn Join Server. Không cần modpack. Server dedicated có thể không tự hiện ở danh sách LAN; dùng Add Server hoặc Direct Connection.

Whitelist đã bật, hiện có `Littlecuong`. Thêm tên nhân vật của bạn bè bằng console trước khi họ vào chơi. Chưa mở cổng Internet. Nếu IP DHCP đổi, cần cập nhật địa chỉ server và bind IP. Nên nối Ethernet và đặt DHCP reservation trên router.

## Quản lý từ Windows

Chạy `manage.ps1` trong thư mục này, ví dụ:

```powershell
.\manage.ps1 status
.\manage.ps1 start
.\manage.ps1 stop
.\manage.ps1 restart
.\manage.ps1 logs
.\manage.ps1 backup
.\manage.ps1 backups
.\manage.ps1 console 'list'
.\manage.ps1 console 'whitelist add TenNhanVat'
.\manage.ps1 console 'whitelist on'
```

`stop` chỉ dừng Minecraft, vẫn giữ Ubuntu chạy. `start` bật lại world hiện tại. Service được enable để tự chạy sau reboot, tự restart nếu crash. Để ngừng tự chạy sau reboot: SSH rồi `sudo -n systemctl disable --now vhbchieu-minecraft.service`; bật lại bằng `enable --now`. Dùng systemctl qua manage để dừng thay vì kill hoặc ngắt điện.

Console chỉ dành quản trị, không công khai. Để cấp quyền operator khi thật sự cần: `op TenNhanVat`; chưa có OP nào được cấp tự động. Khi bật whitelist, thêm đủ bạn bè trước.

## Backup mỗi giờ

- Đích HDD: `/mnt/data/minecraft-server/backups`.
- Mỗi đầu giờ, giữ 7 ngày. Khi máy tắt sẽ chạy bù một lần sau khi bật.
- Sao lưu cả world, Nether, End, dữ liệu nhân vật, config và jar pin. Có file SHA-256 kèm archive.
- Khi backup đang chụp world, autosave được tạm dừng và bật lại ngay sau copy; không dừng phiên chơi.
- `manage.ps1 backup` chạy thử một bản ngay; `backups` xem lịch timer, file và journal.

## Restore khi cần

Chỉ làm khi muốn phục hồi world về thời điểm backup (tiến độ sau đó sẽ không xuất hiện trong world phục hồi). SSH, chọn archive rồi xác minh bằng `sha256sum -c <archive>.sha256` từ thư mục backup. Dừng Minecraft bằng systemctl. Giải nén vào thư mục mới, **giữ runtime cũ để rollback**, rồi copy `minecraft-server/runtime/` trong archive thành `/srv/minecraft-server/runtime`. Đặt owner `vhbmc:vhbmc`, chạy đúng jar/Java ghi trong backup, khởi động lại và kiểm tra log/status trước khi vào chơi. Không restore đè world đang chạy.

Chi tiết thiết kế: [docs/core/runtime-and-backup.md](docs/core/runtime-and-backup.md). Quy tắc làm việc: [AGENTS.md](AGENTS.md). Bằng chứng kiểm tra: [VERIFICATION.md](VERIFICATION.md).
