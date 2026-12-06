#!/usr/bin/env bash
# Build against the exact API already deployed with Paper; no dependency downloads.
set -euo pipefail
cd "$(dirname "$0")"
runtime="${1:-/srv/minecraft-server/runtime}"
classpath="$(find "$runtime/libraries" "$runtime/versions" -name '*.jar' -printf '%p:' | sed 's/:$//')"
build_dir="$(mktemp -d)"
trap 'rm -rf -- "$build_dir"' EXIT
find src/main/java -name '*.java' -print > "$build_dir/sources"
javac --release 25 -encoding UTF-8 -cp "$classpath" -d "$build_dir/classes" @"$build_dir/sources"
mkdir -p build
jar --create --date=2026-12-06T00:00:00Z --file build/SharedSpawn-1.0.0.jar -C "$build_dir/classes" . -C src/main/resources .
if [[ -f src/test/java/vn/vhbchieu/sharedspawn/SharedSpawnCheck.java ]]; then
    javac --release 25 -encoding UTF-8 -cp "$classpath:$build_dir/classes" -d "$build_dir/test" src/test/java/vn/vhbchieu/sharedspawn/SharedSpawnCheck.java
    java -cp "$classpath:$build_dir/classes:$build_dir/test" vn.vhbchieu.sharedspawn.SharedSpawnCheck
fi
sha256sum build/SharedSpawn-1.0.0.jar
