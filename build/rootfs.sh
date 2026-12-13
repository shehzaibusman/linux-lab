#!/bin/sh
# Runs inside an i386 Alpine container. Writes /out/vmlinuz and /out/initrd.gz.
set -eu
apk add --no-cache cpio gzip openssl >/dev/null
R=/tmp/root
mkdir -p "$R/etc/apk"
cp -r /etc/apk/keys "$R/etc/apk/"
cp /etc/apk/repositories "$R/etc/apk/"

# Base system and the tools the challenges use
apk add --root "$R" --initdb --no-cache --no-scripts \
  alpine-baselayout alpine-baselayout-data busybox busybox-binsh busybox-extras musl-utils \
  apk-tools alpine-release bash bash-completion nano less sudo coreutils findutils grep \
  procps-ng iproute2 iputils-ping curl ncurses-terminfo-base sed gawk diffutils busybox-suid >/dev/null
chroot "$R" /bin/busybox --install -s 2>/dev/null || true
chroot "$R" /bin/busybox-extras --install -s 2>/dev/null || true
chroot "$R" /bin/bbsuid --install 2>/dev/null || true

# Kernel (bzImage) from the linux-virt package
mkdir -p /tmp/k && cd /tmp/k && apk fetch --no-cache linux-virt >/dev/null && tar -xzf linux-virt-*.apk boot/vmlinuz-virt 2>/dev/null
cp /tmp/k/boot/vmlinuz-virt /out/vmlinuz

# Offline package repository, so "apk add tree" works with no network
mkdir -p "$R/var/lib/lab-repo/x86" /tmp/repo && cd /tmp/repo
apk fetch --no-cache tree htop lsof >/dev/null
KEY=/tmp/linux-lab.rsa
openssl genrsa -out "$KEY" 2048 2>/dev/null
openssl rsa -in "$KEY" -pubout -out "$KEY.pub" 2>/dev/null
apk mkndx --sign-key "$KEY" -o APKINDEX.tar.gz *.apk
cp *.apk APKINDEX.tar.gz "$R/var/lib/lab-repo/x86/"
rm -f "$R/usr/bin/tree"  # BusyBox has a tiny tree; the challenge installs the real one
cp "$KEY.pub" "$R/etc/apk/keys/"
echo /var/lib/lab-repo > "$R/etc/apk/repositories"

# Configuration files
cp -r /src/overlay/. "$R/"
mknod -m 600 "$R/dev/console" c 5 1 2>/dev/null || true
chmod 755 "$R/init" "$R/etc/lab-init"
chroot "$R" /bin/sh -c '
  adduser -D -s /bin/bash -g "Linux learner" learner
  passwd -u learner >/dev/null 2>&1 || true
  echo "learner ALL=(ALL) NOPASSWD: ALL" > /etc/sudoers.d/learner
  chmod 440 /etc/sudoers.d/learner
  chown -R learner:learner /home/learner
  chmod 644 /home/learner/.bashrc /home/learner/.bash_profile
'
rm -rf "$R/var/cache/apk/"* "$R/usr/share/man" "$R/usr/share/doc"

cd "$R" && find . | cpio -o -H newc 2>/dev/null | gzip -9 > /out/initrd.gz
ls -la /out
