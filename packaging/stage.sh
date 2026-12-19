#!/bin/sh
# Shared payload for all three native Linux packages.
set -eu
dest=${1:?Usage: stage.sh DESTDIR}
case "$dest" in /|.) exit 2 ;; esac
share=$dest/usr/share
app=$share/printerpenguin
install -Dm755 packaging/launcher "$dest/usr/bin/printerpenguin"
install -Dm644 packaging/PrinterPenguin.desktop "$share/applications/PrinterPenguin.desktop"
install -Dm644 LICENSE "$share/licenses/printerpenguin/LICENSE"
install -Dm644 LICENSE "$share/doc/printerpenguin/copyright"
install -Dm644 README.md README.en.md -t "$share/doc/printerpenguin"
install -Dm644 docs/handleiding.md docs/guide.md -t "$share/doc/printerpenguin/docs"
# The offline help must still work when a distribution excludes /usr/share/doc.
install -Dm644 docs/handleiding.md docs/guide.md -t "$app/docs"
install -Dm644 printerpenguin/*.py -t "$app/printerpenguin"
for size in 16 22 24 32 48 64 128 256 512; do
    file="$size-apps-com.infodatek.printerpenguin.png"
    install -Dm644 "icons/$file" "$app/icons/$file"
    dir="$share/icons/hicolor/${size}x${size}/apps"
    mkdir -p "$dir"
    ln -s "../../../../printerpenguin/icons/$file" "$dir/com.infodatek.printerpenguin.png"
done
