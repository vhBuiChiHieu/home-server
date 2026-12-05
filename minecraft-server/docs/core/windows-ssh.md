# SSH từ Windows

`ssh.ps1` là nguồn mặc định SSH dùng chung cho lệnh trực tiếp và `manage.ps1`. Script chạy trên Windows có OpenSSH client, không cần cài lên Ubuntu hoặc sửa SSH config/profile của máy.

Mặc định: target `vhbchieu@192.168.1.245`, `BatchMode=yes`, `ConnectTimeout=10`, `StrictHostKeyChecking=yes`, `HostKeyAlias=192.168.1.246`. HostKeyAlias dùng khóa host đã xác minh dưới IP cũ; không phải địa chỉ kết nối. Không đọc private key.

```powershell
# Chạy từ thư mục minecraft-server
.\ssh.ps1 'whoami; hostname; uptime'
.\ssh.ps1 'sudo -n id'
.\ssh.ps1                         # Shell tương tác, vẫn dùng SSH key
.\ssh.ps1 -ShowConfig              # Xem cấu hình hiệu lực, không kết nối
.\ssh.ps1 'uptime' -Option @{ConnectTimeout=20; ServerAliveInterval=30}
.\ssh.ps1 'uptime' -Target 'vhbchieu@192.168.1.245' -Option @{Port=22}
.\manage.ps1 status -Option @{ConnectTimeout=20}
```

`-Option` nhận hashtable tên cấu hình OpenSSH và giá trị; tên không phân biệt hoa/thường. Các giá trị truyền vào thay thế mặc định trước khi tạo argv, tùy chọn mới được thêm vào. `-Target` thay user/địa chỉ kết nối; khi chuyển sang máy khác cần truyền HostKeyAlias phù hợp với khóa đã xác minh. Các thay đổi chỉ áp dụng lần gọi đó.

Lệnh Ubuntu là một chuỗi sau target, không qua Invoke-Expression. Dùng nháy đơn PowerShell nếu muốn `$`, dấu backtick hoặc dấu ngoặc kép được chuyển cho shell Ubuntu. Script chuyển nguyên chuỗi cho SSH, không tự escape hoặc nội suy thêm. Lệnh console Minecraft vẫn được encode bởi `manage.ps1` như trước.

Script trả mã thoát SSH/lệnh từ xa cho caller; `manage.ps1` báo lỗi khi khác 0. Không đổi quyền sudo, host key, dịch vụ hoặc world. `BatchMode=yes` tránh chờ mật khẩu; dùng `sudo -n` cho tác vụ đã được phép.
