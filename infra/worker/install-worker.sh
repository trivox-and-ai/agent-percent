#!/usr/bin/env bash
# install-worker.sh — make this PC an Agent% worker: a locked-down user the orchestrator on the
# server may reach over the VPN, with a hard disk cap and CPU/memory limits.
#
# Run as root on the worker PC. Safe to run again (it converges, it does not duplicate).
#
#   sudo ./install-worker.sh --name <worker-name> --orchestrator-ip <v4>[,<v6>] --pubkey <file>
#
# Options (defaults in brackets):
#   --user       worker account                         [apworker]
#   --disk       hard cap of the worker's storage        [200G]
#   --cpus       CPU cores it may use at most            [6]
#   --mem-high   memory above which it is throttled      [12G]
#   --mem-max    memory above which it is killed (OOM)   [16G]
#
# What it changes (all of it is undone by uninstall-worker.sh):
#   packages     podman, passt, fuse-overlayfs (rootless containers; the worker gets no docker group)
#   storage      /var/lib/<user>/disk.img, a sparse ext4 image of --disk size inside its own btrfs
#                subvolume (so Timeshift snapshots of / do not hold it), mounted at /srv/<user>;
#                the worker's home and container storage live there, so the cap is hard
#   account      <user>, no password, no sudo, no docker; lingering on so its jobs survive a dropped
#                SSH connection
#   limits       systemd slice of that user: CPUQuota, MemoryHigh/Max, low CPU/IO weight so the
#                desktop always wins
#   ssh          only the orchestrator's key, only from the orchestrator's VPN addresses, no
#                forwarding of any kind; the key file is root-owned so the worker cannot add keys
#   egress       an nftables table: the worker may reach the internet and the VPN DNS, nothing on
#                the LAN, the VPN or this PC's loopback
#   description  /etc/<user>/worker.json and /usr/local/bin/ap-worker-info, which the orchestrator
#                reads to learn what it may use
#   switches     /usr/local/bin/ap-worker-off and ap-worker-on for the maintainer
set -euo pipefail

NAME="" ; ORCH_IPS="" ; PUBKEY_FILE=""
WUSER=apworker ; DISK=200G ; CPUS=6 ; MEM_HIGH=12G ; MEM_MAX=16G

while [ $# -gt 0 ]; do
  case "$1" in
    --name) NAME=$2; shift 2 ;;
    --orchestrator-ip) ORCH_IPS=$2; shift 2 ;;
    --pubkey) PUBKEY_FILE=$2; shift 2 ;;
    --user) WUSER=$2; shift 2 ;;
    --disk) DISK=$2; shift 2 ;;
    --cpus) CPUS=$2; shift 2 ;;
    --mem-high) MEM_HIGH=$2; shift 2 ;;
    --mem-max) MEM_MAX=$2; shift 2 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

die() { echo "install-worker: $*" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || die "run as root (sudo)"
[ -n "$NAME" ] && [ -n "$ORCH_IPS" ] && [ -n "$PUBKEY_FILE" ] || die "--name, --orchestrator-ip and --pubkey are required"
[ -r "$PUBKEY_FILE" ] || die "cannot read $PUBKEY_FILE"
PUBKEY=$(head -n1 "$PUBKEY_FILE")
case "$PUBKEY" in ssh-ed25519\ *|ecdsa-sha2-*|sk-ssh-ed25519@*) ;; *) die "$PUBKEY_FILE is not an SSH public key" ;; esac
case "$PUBKEY" in *PRIVATE*) die "that is a private key; give the .pub file" ;; esac
[ "$CPUS" -ge 1 ] && [ "$CPUS" -le "$(nproc)" ] || die "--cpus must be 1..$(nproc)"

STATE=/var/lib/$WUSER          # btrfs subvolume holding the image
IMG=$STATE/disk.img
MNT=/srv/$WUSER                # the worker's whole world
WHOME=$MNT/home
ETC=/etc/$WUSER
MOUNT_UNIT=$(systemd-escape -p --suffix=mount "$MNT")

echo "== packages"
pacman -S --needed --noconfirm podman passt fuse-overlayfs

echo "== storage: $DISK cap at $MNT"
if [ ! -d "$STATE" ]; then
  if [ "$(stat -f -c %T /var/lib)" = btrfs ]; then
    btrfs subvolume create "$STATE"
  else
    mkdir -p "$STATE"
  fi
fi
chmod 700 "$STATE"
if [ ! -f "$IMG" ]; then
  touch "$IMG"
  chattr +C "$IMG" 2>/dev/null || true        # no copy-on-write for an image file on btrfs
  truncate -s "$DISK" "$IMG"                   # sparse: uses only what is written
  mkfs.ext4 -F -q -m 0 -L "$WUSER" "$IMG"
else
  # growing the cap later: sudo ./install-worker.sh ... --disk 300G (shrinking is not done here)
  cur=$(stat -c %s "$IMG"); want=$(numfmt --from=iec "$DISK")
  if [ "$want" -gt "$cur" ]; then
    truncate -s "$DISK" "$IMG"
    if mountpoint -q "$MNT"; then
      losetup -c "$(findmnt -no SOURCE "$MNT")"; resize2fs "$(findmnt -no SOURCE "$MNT")"
    else
      e2fsck -fp "$IMG"; resize2fs "$IMG"
    fi
  fi
fi
mkdir -p "$MNT"
cat > "/etc/systemd/system/$MOUNT_UNIT" <<EOF
[Unit]
Description=Agent% worker storage ($DISK cap)

[Mount]
What=$IMG
Where=$MNT
Type=ext4
Options=loop,nodev,nosuid,noatime

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now "$MOUNT_UNIT"

echo "== account $WUSER"
if ! id "$WUSER" >/dev/null 2>&1; then
  useradd --create-home --home-dir "$WHOME" --shell /bin/bash --user-group \
          --comment "Agent% worker" "$WUSER"
fi
usermod -p '*' "$WUSER"   # no password at all; sshd still takes keys ("!" would lock it out)
for g in docker wheel; do   # never root-equivalent; only touch the group if it is actually a member
  if id -nG "$WUSER" | tr ' ' '\n' | grep -qx "$g"; then gpasswd -d "$WUSER" "$g"; fi
done
WUID=$(id -u "$WUSER")
chown "$WUSER:$WUSER" "$WHOME"; chmod 700 "$WHOME"
# rootless podman: a subordinate id range that collides with nobody else's
if ! grep -q "^$WUSER:" /etc/subuid; then
  start=$(awk -F: 'BEGIN{m=100000} {e=$2+$3; if(e>m)m=e} END{print m}' /etc/subuid /etc/subgid)
  usermod --add-subuids "$start-$((start+65535))" --add-subgids "$start-$((start+65535))" "$WUSER"
fi
loginctl enable-linger "$WUSER"
# podman storage inside the capped disk (default is already under ~, which is on it); be explicit
install -d -o "$WUSER" -g "$WUSER" -m 700 "$WHOME/.config" "$WHOME/.config/containers" \
        "$WHOME/.config/environment.d" "$WHOME/jobs" "$WHOME/cache" "$WHOME/tmp"
# temporary files stay inside the cap too (/var/tmp would be on this PC's own disk)
printf 'TMPDIR=%s/tmp\n' "$WHOME" > "$WHOME/.config/environment.d/10-tmp.conf"
touch "$WHOME/.bashrc"
grep -q '^export TMPDIR=' "$WHOME/.bashrc" || echo "export TMPDIR=$WHOME/tmp" >> "$WHOME/.bashrc"
chown "$WUSER:$WUSER" "$WHOME/.config/environment.d/10-tmp.conf" "$WHOME/.bashrc"
cat > "$WHOME/.config/containers/storage.conf" <<EOF
[storage]
driver = "overlay"
graphroot = "$WHOME/.local/share/containers/storage"
EOF
chown "$WUSER:$WUSER" "$WHOME/.config/containers/storage.conf"

echo "== limits: $CPUS cores, memory $MEM_HIGH soft / $MEM_MAX hard"
install -d "/etc/systemd/system/user-$WUID.slice.d"
cat > "/etc/systemd/system/user-$WUID.slice.d/50-ap-worker.conf" <<EOF
# Agent% worker limits; the desktop user always wins (low weights).
[Slice]
CPUQuota=$((CPUS * 100))%
CPUWeight=20
IOWeight=20
MemoryHigh=$MEM_HIGH
MemoryMax=$MEM_MAX
MemorySwapMax=2G
TasksMax=4096
EOF
systemctl daemon-reload

echo "== ssh: key only, from the orchestrator only, no forwarding"
install -d -m 755 "$ETC"
from=$(echo "$ORCH_IPS" | tr -d ' ')
umask 022
printf 'from="%s",restrict,pty %s\n' "$from" "$PUBKEY" > "$ETC/authorized_keys"
chown root:root "$ETC/authorized_keys"; chmod 644 "$ETC/authorized_keys"
# "zz-" sorts after 99-archlinux.conf; a Match block ends at the end of its included file
cat > /etc/ssh/sshd_config.d/zz-ap-worker.conf <<EOF
# Agent% worker: only the orchestrator's key, kept where the worker cannot write.
Match User $WUSER
    AuthenticationMethods publickey
    AuthorizedKeysFile $ETC/authorized_keys
    AuthorizedKeysCommand none
    AllowTcpForwarding no
    AllowStreamLocalForwarding no
    AllowAgentForwarding no
    X11Forwarding no
    PermitTunnel no
    PermitUserRC no
EOF
sshd -t
systemctl reload sshd

echo "== egress: internet yes; LAN, VPN and loopback no"
cat > "$ETC/egress.nft" <<EOF
table inet ap_worker
delete table inet ap_worker
table inet ap_worker {
  set blocked4 { type ipv4_addr; flags interval; elements = {
      10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 169.254.0.0/16,
      100.64.0.0/10, 127.0.0.0/8, 224.0.0.0/4 } }
  set blocked6 { type ipv6_addr; flags interval; elements = {
      ::1/128, fc00::/7, fe80::/10, ff00::/8 } }
  chain out {
    type filter hook output priority filter; policy accept;
    meta skuid != $WUID accept
    ct state established,related accept
    ip daddr 100.100.100.100 meta l4proto { udp, tcp } th dport 53 accept
    ip6 daddr fd7a:115c:a1e0::53 meta l4proto { udp, tcp } th dport 53 accept
    fib daddr type local counter reject      # any address of this PC itself, v4 or v6
    ip daddr @blocked4 counter reject
    ip6 daddr @blocked6 counter reject
  }
}
EOF
cat > /etc/systemd/system/ap-worker-egress.service <<EOF
[Unit]
Description=Agent% worker egress rules
After=network-pre.target nftables.service ufw.service
Wants=network-pre.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/bin/nft -f $ETC/egress.nft
ExecStop=/usr/bin/nft delete table inet ap_worker

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable ap-worker-egress.service
systemctl restart ap-worker-egress.service

echo "== self-description for the orchestrator"
cat > "$ETC/worker.json" <<EOF
{
  "schema": 1,
  "name": "$NAME",
  "user": "$WUSER",
  "workdir": "$WHOME/jobs",
  "cachedir": "$WHOME/cache",
  "limits": { "disk": "$DISK", "cpus": $CPUS, "memory_high": "$MEM_HIGH", "memory_max": "$MEM_MAX" },
  "runtime": { "containers": "podman (rootless)", "gpu": "none", "arch": "$(uname -m)" },
  "network": "internet only; no LAN, no VPN peers, no loopback services of this PC",
  "availability": "best effort: the PC may sleep, reboot or be switched off at any time; the maintainer can turn the worker off (ap-worker-off)",
  "rules": [
    "Run long jobs detached: systemd-run --user --unit=<job> ..., never tied to the SSH session.",
    "Everything a job needs comes in with it and everything it produces goes back; nothing on this PC is the only copy.",
    "Make jobs resumable: they can be killed at any moment.",
    "Keep under the disk cap: clean jobs/ and prune images; cache/ is yours to manage.",
    "Nothing secret goes here: this is the maintainer's own PC."
  ]
}
EOF
chmod 644 "$ETC/worker.json"

cat > /usr/local/bin/ap-worker-info <<EOF
#!/bin/sh
# Prints the worker's description and its live state as one JSON object.
set -eu
CONF=$ETC/worker.json
enabled=true; [ -e $ETC/disabled ] && enabled=false
disk=\$(df -B1 --output=size,used,avail $MNT | tail -1)
mem=\$(awk '/MemAvailable/{print \$2*1024}' /proc/meminfo)
load=\$(cut -d' ' -f1-3 /proc/loadavg | tr ' ' ',')
up=\$(cut -d. -f1 /proc/uptime)
# is the maintainer at the desktop? (any active graphical session that is not the worker)
seated=false
for s in \$(loginctl list-sessions --no-legend | awk '{print \$1}'); do
  if [ "\$(loginctl show-session "\$s" -p Type --value)" != tty ] && \
     [ "\$(loginctl show-session "\$s" -p Active --value)" = yes ] && \
     [ "\$(loginctl show-session "\$s" -p Name --value)" != $WUSER ]; then seated=true; fi
done
set -- \$disk
printf '{"worker":%s,"state":{"enabled":%s,"disk_bytes":{"size":%s,"used":%s,"free":%s},"mem_available_bytes":%s,"load":[%s],"uptime_s":%s,"maintainer_at_desk":%s}}\n' \
  "\$(cat \$CONF)" "\$enabled" "\$1" "\$2" "\$3" "\$mem" "\$load" "\$up" "\$seated"
EOF
chmod 755 /usr/local/bin/ap-worker-info

cat > /usr/local/bin/ap-worker-off <<EOF
#!/bin/sh
# Maintainer's switch: refuse the orchestrator and stop everything the worker runs. Data stays.
set -eu
[ "\$(id -u)" -eq 0 ] || exec sudo "\$0" "\$@"
touch $ETC/disabled
[ -f $ETC/authorized_keys ] && mv $ETC/authorized_keys $ETC/authorized_keys.off
loginctl terminate-user $WUSER 2>/dev/null || true
systemctl stop user@$WUID.service 2>/dev/null || true
echo "worker off: no logins, nothing running. ap-worker-on to resume."
EOF
cat > /usr/local/bin/ap-worker-on <<EOF
#!/bin/sh
set -eu
[ "\$(id -u)" -eq 0 ] || exec sudo "\$0" "\$@"
[ -f $ETC/authorized_keys.off ] && mv $ETC/authorized_keys.off $ETC/authorized_keys
rm -f $ETC/disabled
systemctl start user@$WUID.service
echo "worker on."
EOF
chmod 755 /usr/local/bin/ap-worker-off /usr/local/bin/ap-worker-on

echo "== checks"
mountpoint -q "$MNT" || die "storage not mounted"
[ "$(df -B1 --output=size "$MNT" | tail -1)" -gt 0 ]
nft list table inet ap_worker >/dev/null || die "egress table missing"
id "$WUSER" | grep -qE '\b(docker|wheel)\b' && die "$WUSER is in docker or wheel"
if sudo -u "$WUSER" curl -s -m 5 -o /dev/null https://github.com; then echo "ok: internet reachable"
else echo "WARN: the worker has no internet"; fi
# loopback: a listener root can reach and the worker must not
python3 -I -m http.server 47999 --bind 127.0.0.1 --directory /var/empty >/dev/null 2>&1 &
LP=$!; sleep 1
curl -s -m 3 -o /dev/null http://127.0.0.1:47999/ || { kill $LP; die "test listener did not start"; }
if sudo -u "$WUSER" curl -s -m 3 -o /dev/null http://127.0.0.1:47999/; then kill $LP; die "loopback reachable by the worker"; fi
kill $LP; echo "ok: loopback refused (root reached the same listener)"
# LAN: the rule's own counter must move when the worker tries the default gateway
count() { nft list table inet ap_worker | grep '@blocked4' | grep -o 'packets [0-9]*' | awk '{print $2}'; }
gw=$(ip -4 route show default | awk '{print $3; exit}')
before=$(count); sudo -u "$WUSER" curl -s -m 3 -o /dev/null "http://$gw/" || true; after=$(count)
if [ "${after:-0}" -gt "${before:-0}" ]; then echo "ok: LAN refused by the rule"
else die "the default gateway was not stopped by the egress rule"; fi
/usr/local/bin/ap-worker-info >/dev/null && echo "ok: ap-worker-info"
echo "done: $NAME is a worker. Next: its VPN rule (\"Adding a PC\" in the worker guide)."
