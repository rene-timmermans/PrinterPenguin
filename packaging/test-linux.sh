#!/bin/sh
# Run in a clean container, outside the build environment.
set -eu
family=$1
export DEBIAN_FRONTEND=noninteractive
case "$family" in
    debian)
        if ! apt-get -o APT::Update::Error-Mode=any -o Acquire::Retries=2 update; then
            test -f /etc/apt/sources.list.d/ubuntu.sources
            sed -i -E 's#https?://(archive|security)\.ubuntu\.com/ubuntu/?#http://mirrors.edge.kernel.org/ubuntu/#g' /etc/apt/sources.list.d/ubuntu.sources
            apt-get -o APT::Update::Error-Mode=any -o Acquire::Retries=3 update
        fi
        apt-get -o Acquire::Retries=3 install -y ./printpenguin_*_all.deb
        ;;
    fedora) dnf install -y ./printpenguin-*.rpm ;;
    arch)
        pacman -Syu --noconfirm
        pacman -U --noconfirm ./printpenguin-*.pkg.tar.zst
        ;;
    *) exit 2 ;;
esac
cd /tmp
test -x /usr/bin/printpenguin
grep -Fxq 'Categories=Qt;KDE;Office;' /usr/share/applications/PrintPenguin.desktop
test -s /usr/share/icons/hicolor/256x256/apps/com.infodatek.printpenguin.png
test -s /usr/share/licenses/printpenguin/LICENSE
command -v ip
printpenguin --selftest
case "$family" in
    debian) apt-get remove -y printpenguin ;;
    fedora) dnf remove -y printpenguin ;;
    arch) pacman -R --noconfirm printpenguin ;;
esac
test ! -e /usr/bin/printpenguin
test ! -e /usr/share/applications/PrintPenguin.desktop
test ! -L /usr/share/icons/hicolor/256x256/apps/com.infodatek.printpenguin.png
