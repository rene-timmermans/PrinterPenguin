#!/bin/sh
# Run in a disposable build container with the versioned source archive in $PWD.
set -eu
family=$1
version=$2
base="printerpenguin-$version"
mkdir -p packages
export DEBIAN_FRONTEND=noninteractive
case "$family" in
    debian)
        apt-get -o Acquire::Retries=3 update
        apt-get install -y --no-install-recommends python3 python3-pyside6.qtcore python3-pyside6.qtgui \
            python3-pyside6.qtwidgets python3-pyside6.qtprintsupport python3-pyside6.qttest python3-pyside6.qtnetwork \
            qt6-qpa-plugins fonts-dejavu-core iproute2 desktop-file-utils
        ;;
    fedora)
        dnf install -y rpm-build tar gzip python3 python3-pyside6 dejavu-sans-fonts iproute desktop-file-utils
        ;;
    arch)
        pacman -Syu --noconfirm --needed base-devel pyside6 ttf-dejavu iproute2 desktop-file-utils xdg-utils
        ;;
    *) exit 2 ;;
esac
(
    cd "$base"
    desktop-file-validate packaging/PrinterPenguin.desktop
    python3 -m unittest discover -s tests -v
)
case "$family" in
    debian)
        (cd "$base" && sh packaging/stage.sh ../root)
        mkdir -p root/DEBIAN
        sed "s/@VERSION@/$version/g" "$base/packaging/control.in" > root/DEBIAN/control
        echo "Installed-Size: $(du -sk root/usr | cut -f1)" >> root/DEBIAN/control
        dpkg-deb --root-owner-group --build root "packages/printerpenguin_${version}-1_all.deb"
        ;;
    fedora)
        top=$(mktemp -d)
        mkdir -p "$top/SOURCES"
        cp "$base.tar.gz" "$top/SOURCES/"
        rpmbuild -bb --define "_topdir $top" --define 'dist %{nil}' \
            --define "pp_version $version" "$base/packaging/printerpenguin.spec"
        cp "$top/RPMS/noarch/$base-1.noarch.rpm" packages/
        ;;
    arch)
        useradd -m builder
        mkdir /home/builder/pkg
        cp "$base.tar.gz" /home/builder/pkg/
        checksum=$(sha256sum "$base.tar.gz" | cut -d' ' -f1)
        sed -e "s/@VERSION@/$version/g" -e "s/@SHA256@/$checksum/g" \
            "$base/packaging/PKGBUILD.in" > /home/builder/pkg/PKGBUILD
        chown -R builder /home/builder/pkg
        su builder -c 'cd /home/builder/pkg && makepkg --noconfirm'
        cp "/home/builder/pkg/$base-1-any.pkg.tar.zst" packages/
        ;;
esac
