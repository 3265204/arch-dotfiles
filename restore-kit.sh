#!/usr/bin/env bash
# Copy this script into the offline recovery kit, beside desktop-recovery.tar.gz.
set -euo pipefail

kit="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
apply=0
apps=(--apps)
for arg in "$@"; do
    case "$arg" in
        --apply) apply=1 ;;
        --desktop-only) apps=() ;;
        *) echo "用法: bash restore.sh [--apply] [--desktop-only]" >&2; exit 2 ;;
    esac
done

archive="$kit/desktop-recovery.tar.gz"
repo="$HOME/.local/share/arch-dotfiles/arch-dotfiles"
test -f "$archive" || { echo "恢复套件缺少 desktop-recovery.tar.gz" >&2; exit 1; }
if [[ -f "$kit/SHA256SUMS" ]]; then
    (cd "$kit" && sha256sum -c SHA256SUMS)
fi

if [[ "$apply" == 0 ]]; then
    printf '预览：更新 Arch 软件源与系统，安装 git/python，克隆 arch-dotfiles，然后恢复桌面。\n'
    printf 'python bootstrap.py --apply --full'
    for app_flag in "${apps[@]}"; do printf ' %q' "$app_flag"; done
    printf ' --personal %q\n' "$archive"
    exit 0
fi

if [[ "$(id -u)" == 0 ]]; then
    echo "请以普通用户执行，脚本仅在安装系统软件时使用 sudo。" >&2
    exit 1
fi
if pgrep -u "$(id -u)" -x plasmashell >/dev/null; then
    echo "请退出 Plasma 会话，从 TTY 运行恢复套件。" >&2
    exit 1
fi
if ! pacman-conf --repo-list | grep -Fxq multilib; then
    echo "请先在 /etc/pacman.conf 启用 Arch 官方 multilib 仓库。" >&2
    exit 1
fi

sudo pacman -Syu --needed git python
if [[ ! -d "$repo" ]]; then
    mkdir -p "$(dirname "$repo")"
    git clone https://github.com/3265204/arch-dotfiles.git "$repo"
else
    test "$(git -C "$repo" remote get-url origin)" = https://github.com/3265204/arch-dotfiles.git
    test -z "$(git -C "$repo" status --porcelain)"
    git -C "$repo" pull --ff-only
fi
cd "$repo"
python bootstrap.py --apply --full "${apps[@]}" --personal "$archive"
