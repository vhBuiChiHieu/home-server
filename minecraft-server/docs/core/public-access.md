# Truy cập Internet qua Playit.gg

Owner yêu cầu mở Minecraft Java qua Playit.gg ngày 2026-12-04. Agent `2.1.0` (gói Debian `2.1.0-1`) đã cài trên Ubuntu từ kho chính thức `https://packages.playit.gg/data/debian`; chữ ký apt được kiểm tra bằng key riêng `/usr/share/keyrings/playit.gpg`, repo tại `/etc/apt/sources.list.d/playit.list`.

## Luồng kết nối

Người chơi → `dismissed-pasadena.tun.ply.gg` → agent trên Ubuntu → `192.168.1.245:25565`.

Minecraft tự tra DNS SRV `_minecraft._tcp.dismissed-pasadena.tun.ply.gg`; port công khai hiện là **37875**, khác port origin 25565. Trong Minecraft chỉ cần nhập hostname; nếu client không tra SRV, dùng `dismissed-pasadena.tun.ply.gg:37875`.

- Tunnel chọn **Minecraft Java**, origin IP **192.168.1.245**, port **25565**. Không dùng `127.0.0.1`: Paper hiện chỉ bind IP LAN. Tắt PROXY protocol vì Paper chưa bật nhận giao thức này.
- Agent dùng unit có sẵn của gói `playit.service`, chạy user riêng `playit`, đã enable và active; độc lập với `vhbchieu-minecraft.service`.
- Giữ `online-mode=true`, whitelist bật, hiện có `Littlecuong`, `01Komori`; thêm bạn bè bằng console khi owner yêu cầu. Không cần plugin Minecraft.
- Không thay đổi router hoặc DNS Cloudflare. Nếu DHCP đổi IP, cần đồng bộ bind IP, mẫu config và origin tunnel.

## Ghép tài khoản và trạng thái triển khai

Owner đã ghép agent `vhbchieu-sv-agent`; tunnel **VHBchieu Minecraft** đã tạo và bật, tuyến **Automatic (Free)**. Trang quản lý: https://playit.gg/account/tunnels/7931d1ce-d84c-46cd-91e2-ec644985635c/overview .

Status/ping từ Windows qua địa chỉ công khai thành công với protocol **777** của Minecraft 26.3, trả về `VHBchieu Server`, Paper 26.3, 0/6 người. Ping đầu tiên khoảng 297 ms; tuyến Automatic phụ thuộc mạng người chơi, chưa có phiên chơi thật từ mạng ngoài. Tài khoản hiện còn banner nhắc xác minh email; owner nên hoàn tất trong tài khoản Playit.

Kiểm tra từ thư mục dự án Windows:

```powershell
Resolve-DnsName -Type SRV _minecraft._tcp.dismissed-pasadena.tun.ply.gg
python scripts/query-status.py dismissed-pasadena.tun.ply.gg 37875 777
```

Script không tự tra SRV: lấy port thực tế từ DNS khi kiểm tra. Qua tunnel đã thấy probe protocol `-1` bị timeout trong khi `777` thành công, nên truyền protocol đúng; không dựa riêng vào TCP connect để kết luận game hoạt động. Khi đổi phiên bản Minecraft phải lấy protocol mới từ status LAN.

Secret được daemon lưu tại `/etc/playit/playit.toml`; không đưa secret hoặc liên kết đăng nhập/claim vào Git, tài liệu hay backup Minecraft. Backup Minecraft hiện không chứa danh tính Playit; khi dựng host mới có thể ghép agent mới và cập nhật tunnel trong tài khoản owner.

## Vận hành trên Ubuntu

```sh
sudo -n playit status
sudo -n systemctl status playit.service --no-pager
sudo -n systemctl restart playit.service
sudo -n systemctl disable --now playit.service
sudo -n systemctl enable --now playit.service
```

`disable --now` ngừng tunnel và tự chạy sau boot; Minecraft vẫn phục vụ LAN. Dừng Minecraft không tự dừng Playit, nhưng tunnel không thể chuyển tiếp tới game khi Minecraft tắt. Sau restart agent, kết nối có thể mất vài chục giây để phục hồi; `Phase: running` chỉ cho biết daemon chạy, cần status/ping game để xác nhận đầu cuối. Đã thử restart agent và kiểm tra lại tunnel thành công, ping Windows 250–281 ms. Chẩn đoán bằng `/var/log/playit/playit.log` và journal của unit; không công khai log chưa kiểm tra nội dung.

## Cài lại trên Ubuntu

Theo [hướng dẫn gói Linux chính thức](https://packages.playit.gg/), thêm key và repo có `signed-by` riêng, rồi cài `playit` với `--no-install-recommends` cho host không có desktop. Khi dùng apt trên máy đang phục vụ, đặt `NEEDRESTART_MODE=l` cho lệnh cài để chỉ liệt kê dịch vụ cần restart; lên lịch restart riêng nếu cần. Không tự nâng agent định kỳ bằng script dự án.

Nguồn: [gói Linux](https://packages.playit.gg/), [chạy nền bằng systemd](https://playit.gg/support/host-247-with-playit/), và `playit --help`/`playit status` của bản đã cài.
