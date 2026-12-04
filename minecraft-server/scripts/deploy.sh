#!/usr/bin/env bash
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo 'Run via sudo'; exit 1; }
root=/srv/minecraft-server
source_dir=$(cd "$(dirname "$0")/.." && pwd)
[[ "$source_dir" != "$root" ]] || { echo 'Deploy from staging directory'; exit 1; }
mountpoint -q /mnt/data
[[ $(findmnt -rn -M /mnt/data -o UUID) == 9d2ede65-7654-44fe-9ad8-60c94b3d7ac7 ]]
if ! id vhbmc >/dev/null 2>&1; then
  useradd --system --user-group --home-dir "$root" --shell /usr/sbin/nologin vhbmc
fi
install -d -m 755 "$root" "$root/scripts" "$root/systemd" "$root/config" "$root/docs/core"
install -d -o vhbmc -g vhbmc -m 750 "$root/runtime"
install -d -o vhbmc -g vhbmc -m 700 /mnt/data/minecraft-server /mnt/data/minecraft-server/backups
rsync -a --exclude=runtime/ --exclude=__pycache__/ "$source_dir/" "$root/"
chown -R root:root "$root/scripts" "$root/systemd" "$root/config" "$root/docs"
chmod -R go-w "$root"
chmod 755 "$root"
chown root:root "$root"
find "$root/scripts" "$root/systemd" "$root/config" "$root/docs" -type d -exec chmod 755 {} +
find "$root/scripts" "$root/systemd" "$root/config" "$root/docs" -type f -exec chmod 644 {} +
chmod 644 "$root/paper-release.json" "$root/README.md" "$root/AGENTS.md"
chmod 755 "$root/scripts/"*.sh
if [[ ! -f "$root/runtime/server.properties" ]]; then
  install -o vhbmc -g vhbmc -m 640 "$root/config/server.properties" "$root/runtime/server.properties"
fi
if [[ ! -f "$root/runtime/eula.txt" ]]; then
  printf '# EULA accepted by server owner in Codex chat, 2026-12-04\neula=true\n' > "$root/runtime/eula.txt"
  chown vhbmc:vhbmc "$root/runtime/eula.txt"
  chmod 640 "$root/runtime/eula.txt"
fi
touch "$root/.backup.lock"
chown vhbmc:vhbmc "$root/.backup.lock"
sudo -u vhbmc python3 "$root/scripts/fetch-paper.py"
install -m 644 "$root/systemd/"*.service "$root/systemd/"*.timer /etc/systemd/system/
systemd-analyze verify /etc/systemd/system/vhbchieu-minecraft.service /etc/systemd/system/vhbchieu-minecraft-backup.service /etc/systemd/system/vhbchieu-minecraft-backup.timer
systemctl daemon-reload
# This host is serving a persistent game; prevent automatic/lid-triggered sleep.
systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target
systemctl enable --now vhbchieu-minecraft.service
systemctl enable --now vhbchieu-minecraft-backup.timer
