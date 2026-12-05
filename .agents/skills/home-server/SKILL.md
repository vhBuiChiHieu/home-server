---
name: home-server
description: Kết nối SSH và chạy lệnh trên home server Ubuntu của người dùng tại vhbchieu@192.168.1.245 từ Windows PowerShell.
---

# Home server

- Server: `192.168.1.245` (mạng LAN), user: `vhbchieu`, hostname: `vhbchieu-home`. IP DHCP hiện tại được kiểm tra ngày 2026-11-29; chưa cấu hình giữ IP trên router.
- Khóa host SSH đã được lưu dưới IP cũ `192.168.1.246` và đã xác minh khớp với server tại `.245`. Dùng `-o StrictHostKeyChecking=yes -o HostKeyAlias=192.168.1.246` để xác minh bằng khóa đã lưu; alias này không phải địa chỉ kết nối.
- SSH key đã được cấu hình và kiểm tra đăng nhập không cần mật khẩu từ máy Windows này. Private key nằm tại `$env:USERPROFILE\.ssh\id_ed25519`; không đọc hoặc đưa nội dung key vào log.
- Chạy lệnh Linux qua wrapper [ssh.ps1](../../../minecraft-server/ssh.ps1) từ thư mục `minecraft-server`; wrapper là nguồn mặc định SSH dùng chung với `manage.ps1`. Khi đang ở thư mục khác, dùng đường dẫn tuyệt đối `C:\Users\Admin\Desktop\home-server\minecraft-server\ssh.ps1` với toán tử `&`.

```powershell
.\ssh.ps1 'whoami; hostname; uptime'
.\ssh.ps1 'uptime' -Option @{ConnectTimeout=20}
```

Wrapper mặc định `BatchMode=yes`, `ConnectTimeout=10`, `StrictHostKeyChecking=yes`, `HostKeyAlias=192.168.1.246`, target `vhbchieu@192.168.1.245`. Dùng `-Target 'user@ip'` và `-Option @{TenTuyChon=GiaTri}` để ghi đè cho lần gọi hiện tại; xem [hướng dẫn](../../../minecraft-server/docs/core/windows-ssh.md). Không lặp bộ tùy chọn dài trong lệnh tác vụ. Dùng nháy đơn PowerShell để biến và ký tự đặc biệt dành cho shell Ubuntu không bị xử lý ở Windows.

Để mở terminal tương tác:

```powershell
.\ssh.ps1
```

`BatchMode=yes` giúp lệnh tự động báo lỗi thay vì chờ nhập mật khẩu. Nếu kết nối lỗi, kiểm tra mạng LAN và SSH key; không tự tạo đè key hiện có.

## Chạy sudo

User `vhbchieu` đã được cấu hình sudo không cần mật khẩu (`NOPASSWD`). Đã kiểm tra qua SSH ngày 2026-11-01: `sudo -n id` trả về `uid=0(root) gid=0(root) groups=0(root)`.

Khi tác vụ người dùng yêu cầu cần quyền quản trị, dùng `sudo -n` để chạy không tương tác:

```powershell
.\ssh.ps1 'sudo -n id'
```

Không cần lưu hoặc yêu cầu mật khẩu Ubuntu. Quyền `NOPASSWD` thuộc tài khoản `vhbchieu`, không riêng SSH key hiện tại. Nếu `sudo -n` báo cần xác thực, báo lại người dùng để kiểm tra cấu hình thay vì chờ nhập mật khẩu. Chỉ dùng quyền quản trị trong phạm vi tác vụ được yêu cầu.
