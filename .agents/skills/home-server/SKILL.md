---
name: home-server
description: Kết nối SSH và chạy lệnh trên home server Ubuntu của người dùng tại vhbchieu@192.168.1.245 từ Windows PowerShell.
---

# Home server

- Server: `192.168.1.245` (mạng LAN), user: `vhbchieu`, hostname: `vhbchieu-home`. IP DHCP hiện tại được kiểm tra ngày 2026-11-29; chưa cấu hình giữ IP trên router.
- Khóa host SSH đã được lưu dưới IP cũ `192.168.1.246` và đã xác minh khớp với server tại `.245`. Dùng `-o StrictHostKeyChecking=yes -o HostKeyAlias=192.168.1.246` để xác minh bằng khóa đã lưu; alias này không phải địa chỉ kết nối.
- SSH key đã được cấu hình và kiểm tra đăng nhập không cần mật khẩu từ máy Windows này. Private key nằm tại `$env:USERPROFILE\.ssh\id_ed25519`; không đọc hoặc đưa nội dung key vào log.
- Chạy các lệnh Linux theo yêu cầu của người dùng qua SSH từ PowerShell:

```powershell
ssh -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=yes -o HostKeyAlias=192.168.1.246 vhbchieu@192.168.1.245 "whoami; hostname; uptime"
```

Thay phần trong dấu ngoặc kép bằng lệnh cần chạy trên Ubuntu. Chú ý quy tắc quoting của PowerShell để biến và ký tự đặc biệt dành cho shell Ubuntu không bị xử lý ở máy Windows.

Để mở terminal tương tác:

```powershell
ssh -o StrictHostKeyChecking=yes -o HostKeyAlias=192.168.1.246 vhbchieu@192.168.1.245
```

`BatchMode=yes` giúp lệnh tự động báo lỗi thay vì chờ nhập mật khẩu. Nếu kết nối lỗi, kiểm tra mạng LAN và SSH key; không tự tạo đè key hiện có.

## Chạy sudo

User `vhbchieu` đã được cấu hình sudo không cần mật khẩu (`NOPASSWD`). Đã kiểm tra qua SSH ngày 2026-11-01: `sudo -n id` trả về `uid=0(root) gid=0(root) groups=0(root)`.

Khi tác vụ người dùng yêu cầu cần quyền quản trị, dùng `sudo -n` để chạy không tương tác:

```powershell
ssh -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=yes -o HostKeyAlias=192.168.1.246 vhbchieu@192.168.1.245 "sudo -n id"
```

Không cần lưu hoặc yêu cầu mật khẩu Ubuntu. Quyền `NOPASSWD` thuộc tài khoản `vhbchieu`, không riêng SSH key hiện tại. Nếu `sudo -n` báo cần xác thực, báo lại người dùng để kiểm tra cấu hình thay vì chờ nhập mật khẩu. Chỉ dùng quyền quản trị trong phạm vi tác vụ được yêu cầu.
