# Triển khai từ Git

## Nguồn và quyền

- Repository chung: `https://github.com/vhBuiChiHieu/home-server.git`, nhánh `main`; Minecraft nằm trong `minecraft-server/`. Không tạo Git lồng trong thư mục Minecraft.
- Windows: `C:\Users\Admin\Desktop\home-server`, chỉnh sửa/commit/push ở đây.
- Ubuntu: `/home/vhbchieu/home-server`, checkout thuộc `vhbchieu`, remote HTTPS. Đã kiểm tra fetch không tương tác; không lưu token/key vào repository. Khi remote yêu cầu xác thực, dùng quyền đọc của owner hoặc deploy key riêng.
- Production: `/srv/minecraft-server`, mã quản lý do root sở hữu. User `vhbmc` không chạy Git và không ghi vào source.
- Cả hai checkout dùng `pull.ff=only`, `fetch.prune=true`. Windows dùng LF qua `.gitattributes` và config local; Ubuntu dùng `core.autocrlf=input`. Không thay Git config global.

## Lệnh thường dùng

Từ Windows, trong `minecraft-server/`:

```powershell
git add <cac-file-da-sua>
git commit -m "Mo ta thay doi"
git push origin main
.\deploy.ps1 check
.\deploy.ps1 deploy
.\deploy.ps1 status
```

`check` là mặc định. Windows từ chối checkout bẩn, sai nhánh hoặc HEAD khác `origin/main`; truyền SHA dự kiến để Ubuntu từ chối nếu remote đổi giữa chừng. Không tự commit/push, không tự stash/reset/merge conflict. `status` dùng được khi đang sửa local, không fetch.

Từ Ubuntu:

```bash
cd /home/vhbchieu/home-server/minecraft-server
bash scripts/update.sh check
bash scripts/update.sh deploy
bash scripts/update.sh status
```

Có thể chạy ngắn gọn `mc-update check`, `mc-update deploy`, `mc-update status` từ mọi thư mục trên Ubuntu; `/usr/local/bin/mc-update` là symlink tới wrapper root quản lý `/srv/minecraft-server/scripts/mc-update.sh`, gọi checkout trên. Chạy bằng user `vhbchieu`, không thêm `sudo` bên ngoài. Khi setup host mới, sau deploy tạo symlink bằng `sudo -n ln -s /srv/minecraft-server/scripts/mc-update.sh /usr/local/bin/mc-update` nếu tên đó chưa có.

`check`/`deploy` khóa checkout, kiểm tra sạch/nhánh main, fetch rồi fast-forward. `check` cập nhật source checkout nhưng chưa sửa production. `status` xem commit đã triển khai, thời điểm, drift source và ping Minecraft. Trong production không chạy `git pull`.

## Phạm vi và an toàn dữ liệu

1. Dùng `git archive` của SHA xác định để tạo snapshot tạm root quản lý, chỉ lấy subtree Minecraft; bỏ file local không được commit. Từ chối runtime/generated files và symlink.
2. Kiểm tra Python syntax, Bash syntax, systemd units; đối chiếu hash Paper và toàn bộ plugin với pin hiện hành.
3. Từ chối manifest phiên bản, source plugin hoặc template `config/` thay đổi so với production. Các thay đổi này cần migration riêng đã được owner yêu cầu: backup, build/download đúng pin, kiểm tra quyền và áp dụng runtime có chủ đích. Sau migration đồng bộ source/template production rồi chạy deploy để ghi nhận commit. Không coi đổi template là đã đổi runtime.
4. Hiển thị danh sách file thay đổi và có cần restart không. Chạy backup service hiện hành thành công trước khi áp dụng thay đổi. Nếu không đổi file thì chỉ ghi nhận commit và kiểm tra health, không backup/restart lại.
5. Chỉ chép source được quản lý, dùng replace atomic từng file; xóa file đã được bản triển khai trước quản lý nhưng nay bỏ khỏi Git. Không xóa file production ngoài danh sách đó. Lần đầu nhận quản lý không tự dọn các file dư cũ.
6. Khóa `.backup.lock` trong lúc thay source để tránh backup chụp bản đang triển khai; dừng/start ở ngoài khóa để không deadlock với helper hiện hành. Restart khi đổi systemd unit hoặc helper khởi động/dừng/console. Từ chối restart khi có người chơi online. Server đang tắt sẽ giữ tắt.
7. Sau restart chờ log `Done` của lần chạy mới và status/ping protocol 777; deploy không restart cũng kiểm tra ping. Lỗi khi áp dụng/health thì khôi phục source/unit trước đó và bật lại nếu luồng này đã dừng server. Không restore world tự động.

State root-only: `/var/lib/vhbchieu-minecraft-deploy/current.json`, chứa SHA, file hash, thời điểm và nguồn rollback. Bản source trước mỗi lần áp dụng nằm trong `rollback/<UTC>/` cùng thư mục. Đây là bản khôi phục mã quản lý; backup world vẫn nằm trên HDD theo lịch 3 giờ. Không chạy hai triển khai đồng thời. Chỉ ghi state sau khi áp dụng và health thành công.

`scripts/deploy.sh` là bootstrap cài mới; không dùng cho cập nhật thường xuyên. Luồng Git không tự nâng Paper/plugin, không áp template đè cấu hình live, không đổi whitelist/SharedSpawn/time rate/world, không tự bật server vốn đang tắt. Sau thay đổi liên quan Playit, vẫn kiểm tra status/ping công khai riêng; kiểm tra deploy dùng LAN để không phụ thuộc tunnel.

## Kiểm tra khi sửa luồng

Chạy `python3 -m unittest discover -s tests -v` trên Ubuntu: kiểm tra giữ world/file ngoài quản lý, xóa source cũ đúng phạm vi, chặn symlink/runtime, khôi phục source khi health thất bại và quyết định restart. Thêm kiểm tra thực tế `check`, deploy, no-op deploy, drift/status; kiểm tra LAN/public sau lần triển khai đầu. Không tạo unit test giả lập là bằng chứng đã chơi Minecraft.
