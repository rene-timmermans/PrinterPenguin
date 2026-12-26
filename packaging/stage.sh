#!/bin/sh
# Shared payload for all three native Linux packages.
set -eu
dest=${1:?Usage: stage.sh DESTDIR}
case "$dest" in /|.) exit 2 ;; esac
share=$dest/usr/share
app=$share/printpenguin
install -Dm755 packaging/launcher "$dest/usr/bin/printpenguin"
install -Dm644 packaging/PrintPenguin.desktop "$share/applications/PrintPenguin.desktop"
install -Dm644 LICENSE "$share/licenses/printpenguin/LICENSE"
install -Dm644 LICENSE "$share/doc/printpenguin/copyright"
install -Dm644 README.md README.en.md -t "$share/doc/printpenguin"
install -Dm644 docs/handleiding.md docs/guide.md -t "$share/doc/printpenguin/docs"
# The offline help must still work when a distribution excludes /usr/share/doc.
install -Dm644 docs/handleiding.md docs/guide.md -t "$app/docs"
install -Dm644 printpenguin/*.py printpenguin/*.json -t "$app/printpenguin"
for size in 16 22 24 32 48 64 128 256 512; do
    file="$size-apps-com.infodatek.printpenguin.png"
    install -Dm644 "icons/$file" "$app/icons/$file"
    dir="$share/icons/hicolor/${size}x${size}/apps"
    mkdir -p "$dir"
    ln -s "../../../../printpenguin/icons/$file" "$dir/com.infodatek.printpenguin.png"
done
