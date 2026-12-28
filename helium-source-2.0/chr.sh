#!/bin/sh
# run a command inside the rootfs
R=/home/claude/he/root
mountpoint -q $R/proc || mount -t proc proc $R/proc
mountpoint -q $R/sys || mount --rbind /sys $R/sys
mountpoint -q $R/dev || mount --rbind /dev $R/dev
cp /etc/resolv.conf $R/etc/resolv.conf 2>/dev/null
env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 http_proxy="$http_proxy" https_proxy="$https_proxy" chroot $R "$@"
