#!/bin/bash
set -e
cd /home/claude/he
for m in root/dev root/sys root/proc; do umount -R -l $m 2>/dev/null || true; done
rm -rf iso && mkdir -p iso/live iso/boot/grub
rm -f root/usr/sbin/policy-rc.d
cp root/boot/vmlinuz-$(cat kver) iso/live/vmlinuz; cp root/boot/initrd.img-$(cat kver) iso/live/initrd
: > root/etc/resolv.conf; : > root/etc/machine-id
mksquashfs root iso/live/filesystem.squashfs -noappend -comp zstd -Xcompression-level 19 -b 512K -no-progress -wildcards \
  -e 'boot/*' 'var/cache/apt/*' 'var/lib/apt/lists/*' 'var/log/*.log' 'usr/share/doc/*' 'usr/share/man/*' 'usr/include/*' 'tmp/*' > sq.log
cat > iso/boot/grub/grub.cfg <<'G'
set timeout=3
set default=0
insmod all_video
set gfxpayload=keep
menuentry "Helium Linux" { linux /live/vmlinuz boot=live quiet splash loglevel=0 rd.udev.log_level=3 vt.global_cursor_default=0 systemd.show_status=false ${extra}
 initrd /live/initrd }
menuentry "Helium Linux (safe graphics)" { linux /live/vmlinuz boot=live nomodeset
 initrd /live/initrd }
G
grub-mkrescue -o helium.iso iso -- -volid HELIUM > grub.log 2>&1
ls -lh helium.iso
