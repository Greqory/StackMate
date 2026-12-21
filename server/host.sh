#!/bin/bash
# Run one reviewed step at a time on a dedicated Ubuntu 24.04 host.
set -euo pipefail
die() { echo "$1" >&2; exit 1; }
[[ $# == 2 && $2 == --apply ]] || die 'Usage: bash host.sh packages|harden|docker|timers --apply'
[[ $EUID == 0 && $(pwd -P) == /opt/stackmate && $(stat -c %u .) == 0 ]] || die 'Expected root-owned /opt/stackmate on the target.'
python3 review.py verify
# shellcheck source=/dev/null
. /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 24.04 ]] || die 'Unsupported target.'
arch=$(dpkg --print-architecture)
case "$(uname -m):$arch" in
    aarch64:arm64|x86_64:amd64) ;;
    *) die 'Unsupported architecture.' ;;
esac
[[ $arch == "$(python3 -c 'import json; print(json.load(open("preferences.json"))["architecture"])')" ]] || die 'Wrong bundle architecture.'
umask 022

keyring() {
    local file
    file=$(mktemp)
    curl -fsSL --proto '=https' --proto-redir '=https' "$1" -o "$file"
    echo "$2  $file" | sha256sum -c - || die 'Signing key changed. Review upstream before continuing.'
    install -m 0644 "$file" "$3"
    rm -f "$file"
}

private_login() {
    local client cport server sport
    read -r client cport server sport <<< "${SSH_CONNECTION:-}"
    [[ -n $client && -n $cport && -n $server && $server == "$(tailscale ip -4)" && $sport == 22 ]] || die 'Run from a second normal SSH login to the Tailscale IPv4 address.'
    [[ -f /etc/stackmate/recovery-tested ]] || die 'Confirm independent recovery first. See OPERATIONS.md.'
}

case "$1" in
packages)
    apt-get update
    apt-get install -y ca-certificates curl unattended-upgrades restic rclone
    keyring https://pkgs.tailscale.com/stable/ubuntu/noble.noarmor.gpg 3e03dacf222698c60b8e2f990b809ca1b3e104de127767864284e6c228f1fb39 /usr/share/keyrings/stackmate-ts.gpg
    echo 'deb [signed-by=/usr/share/keyrings/stackmate-ts.gpg] https://pkgs.tailscale.com/stable/ubuntu noble main' >/etc/apt/sources.list.d/stackmate-tailscale.list
    apt-get update
    apt-get install -y tailscale
    systemctl enable --now tailscaled
    install -d -m 0700 /etc/stackmate
    touch /etc/stackmate/packages-installed
    echo 'Owner: authenticate with sudo tailscale up in a private terminal. Keep the existing session open.'
    ;;
harden)
    private_login
    sshd -t
    cfg=/etc/ssh/sshd_config.d/00-stackmate.conf
    if [[ ! -e $cfg ]]; then
        printf '%s\n' 'PermitRootLogin no' 'PasswordAuthentication no' 'KbdInteractiveAuthentication no' 'PubkeyAuthentication yes' > "$cfg"
        if ! sshd -t; then rm -f "$cfg"; die 'Invalid SSH configuration; restored.'; fi
    fi
    for rule in 'permitrootlogin no' 'passwordauthentication no' 'kbdinteractiveauthentication no' 'pubkeyauthentication yes'; do
        sshd -T | grep -Fx "$rule" || die 'Conflicting SSH settings. Review before reload.'
    done
    systemctl reload ssh
    printf '%s\n' 'APT::Periodic::Update-Package-Lists "1";' 'APT::Periodic::Unattended-Upgrade "1";' >/etc/apt/apt.conf.d/52stackmate
    systemctl enable --now apt-daily.timer apt-daily-upgrade.timer
    touch /etc/stackmate/ssh-hardened
    echo 'Test another private login before restricting public SSH. This script never changes provider rules.'
    ;;
docker)
    private_login
    if command -v docker >/dev/null && [[ ! -f /etc/apt/sources.list.d/stackmate-docker.list ]]; then
        die 'Existing Docker installation detected. Review separately.'
    fi
    keyring https://download.docker.com/linux/ubuntu/gpg 1500c1f56fa9e26b9b8f42452a553675796ade0807cdce11975eb98170b3a570 /usr/share/keyrings/stackmate-docker.asc
    echo "deb [arch=$arch signed-by=/usr/share/keyrings/stackmate-docker.asc] https://download.docker.com/linux/ubuntu noble stable" >/etc/apt/sources.list.d/stackmate-docker.list
    apt-get update
    apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin iptables
    systemctl enable --now docker
    install -d /etc/systemd/system/docker.service.d
    cat >/etc/systemd/system/docker.service.d/stackmate.conf <<'EOF'
[Service]
ExecStartPost=/bin/sh -ec '/usr/sbin/iptables -w -C DOCKER-USER -d 169.254.169.254/32 -j REJECT || /usr/sbin/iptables -w -I DOCKER-USER 1 -d 169.254.169.254/32 -j REJECT'
EOF
    systemctl daemon-reload
    iptables -w -C DOCKER-USER -d 169.254.169.254/32 -j REJECT || iptables -w -I DOCKER-USER 1 -d 169.254.169.254/32 -j REJECT
    docker compose version
    touch /etc/stackmate/docker-installed
    ;;
timers)
    private_login
    install -m 0644 stackmate@.service stackmate@*.timer /etc/systemd/system/
    systemctl daemon-reload
    systemctl enable --now stackmate@doctor.timer
    if [[ -f /etc/stackmate/backup-tested ]]; then
        systemctl enable --now stackmate@backup.timer stackmate@check.timer
    fi
    ;;
*) die 'Unknown phase.' ;;
esac
