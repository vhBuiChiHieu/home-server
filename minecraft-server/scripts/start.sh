#!/usr/bin/env bash
set -euo pipefail
cd /srv/minecraft-server/runtime
test -f paper.jar
grep -qx 'eula=true' eula.txt
exec 9</srv/minecraft-server/.backup.lock
flock -w 360 -x 9
fifo=/run/vhbchieu-minecraft/console.fifo
if [[ -e "$fifo" && ! -p "$fifo" ]]; then
  echo 'Console path is not a FIFO' >&2
  exit 1
fi
[[ -p "$fifo" ]] || mkfifo -m 600 "$fifo"
exec 3<>"$fifo"
flock -u 9
exec 9<&-
exec /usr/bin/java -Xms2G -Xmx4G -XX:+UseG1GC -XX:+ParallelRefProcEnabled -XX:MaxGCPauseMillis=200 -jar paper.jar --nogui <&3
