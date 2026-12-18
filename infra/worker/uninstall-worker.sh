#!/usr/bin/env bash
# uninstall-worker.sh — undo install-worker.sh. DELETES the worker's storage image (all its data).
#   sudo ./uninstall-worker.sh [--user apworker]
# Packages (podman, passt, fuse-overlayfs) are left installed; remove them with pacman if wanted.
set -euo pipefail
WUSER=apworker
[ "${1:-}" = --user ] && WUSER=$2
[ "$(id -u)" -eq 0 ] || { echo "run as root (sudo)" >&2; exit 1; }
id "$WUSER" >/dev/null 2>&1 || echo "no user $WUSER; removing leftovers only"

STATE=/var/lib/$WUSER ; MNT=/srv/$WUSER ; ETC=/etc/$WUSER
MOUNT_UNIT=$(systemd-escape -p --suffix=mount "$MNT")
printf 'This deletes user %s and everything in %s (%s). Type the user name to go on: ' "$WUSER" "$MNT" "$STATE"
read -r answer; [ "$answer" = "$WUSER" ] || { echo "nothing changed"; exit 1; }

rm -f /etc/ssh/sshd_config.d/zz-ap-worker.conf; sshd -t && systemctl reload sshd
if id "$WUSER" >/dev/null 2>&1; then
  WUID=$(id -u "$WUSER")
  loginctl disable-linger "$WUSER" || true
  loginctl terminate-user "$WUSER" 2>/dev/null || true
  systemctl stop "user@$WUID.service" 2>/dev/null || true
  rm -rf "/etc/systemd/system/user-$WUID.slice.d/50-ap-worker.conf"
  rmdir "/etc/systemd/system/user-$WUID.slice.d" 2>/dev/null || true
  userdel "$WUSER"     # its home is on the image, removed below
fi
systemctl disable --now ap-worker-egress.service 2>/dev/null || true
rm -f /etc/systemd/system/ap-worker-egress.service
systemctl disable --now "$MOUNT_UNIT" 2>/dev/null || true
rm -f "/etc/systemd/system/$MOUNT_UNIT"
systemctl daemon-reload
rmdir "$MNT" 2>/dev/null || true
if [ -d "$STATE" ]; then
  rm -f "$STATE/disk.img"
  btrfs subvolume delete "$STATE" 2>/dev/null || rmdir "$STATE"
fi
rm -rf "$ETC"
rm -f /usr/local/bin/ap-worker-info /usr/local/bin/ap-worker-off /usr/local/bin/ap-worker-on
sed -i "/^$WUSER:/d" /etc/subuid /etc/subgid
echo "worker removed. Remove its VPN rule too (\"Adding a PC\" in the worker guide)."
