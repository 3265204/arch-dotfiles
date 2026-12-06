#!/usr/bin/env python3
"""Prepare a fresh Arch/KDE user environment with optional wallpaper and recovery files."""
import argparse
from pathlib import Path
import subprocess
import sys

from personal import ensure_offline

ROOT = Path(__file__).resolve().parent
WALLPAPER_REPO = "https://github.com/3265204/kde-wallpaper.git"


def run(command, apply):
    print("+", " ".join(str(item) for item in command), flush=True)
    if apply:
        subprocess.run(command, check=True)


def main(args):
    home = args.home.expanduser().resolve()
    if args.personal and args.apply:
        ensure_offline(home)
    if args.personal and not args.personal.is_file():
        raise FileNotFoundError(args.personal)
    if args.packages:
        packages = (ROOT / "packages/desktop.txt").read_text().splitlines()
        run(["sudo", "pacman", "-S", "--needed", *packages], args.apply)

    restore_command = [sys.executable, str(ROOT / "restore.py"), "--home", str(home)]
    if args.apply:
        restore_command.append("--apply")
    run(restore_command, True)

    if args.wallpaper:
        source = args.wallpaper_source or home / ".local/share/arch-dotfiles/kde-wallpaper"
        source = source.expanduser().resolve()
        if not source.exists():
            if args.wallpaper_source:
                raise FileNotFoundError(source)
            if args.apply:
                source.parent.mkdir(parents=True, exist_ok=True)
            run(["git", "clone", WALLPAPER_REPO, str(source)], args.apply)
        if args.apply and not (source / "install.py").is_file():
            raise RuntimeError(f"缺少 KDE Wallpaper 安装入口: {source}")
        install = [sys.executable, str(source / "install.py"), "--home", str(home)]
        if args.apply:
            install.append("--apply")
        run(install, args.apply)

    if args.personal:
        command = [sys.executable, str(ROOT / "personal.py"), "restore", str(args.personal), "--home", str(home)]
        if args.apply:
            command.append("--apply")
        run(command, True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="执行，默认仅预览")
    parser.add_argument("--packages", action="store_true", help="安装桌面所需的官方软件包")
    parser.add_argument("--wallpaper", action="store_true", help="安装独立 KDE Wallpaper 项目")
    parser.add_argument("--wallpaper-source", type=Path, help="使用已存在的 KDE Wallpaper 本地仓库")
    parser.add_argument("--personal", type=Path, help="恢复个人离线恢复包")
    parser.add_argument("--home", type=Path, default=Path.home())
    args = parser.parse_args()
    if args.packages and args.home.expanduser().resolve() != Path.home().resolve():
        parser.error("--packages 会影响本机系统，只能用于当前用户目录")
    if args.wallpaper_source:
        args.wallpaper = True
    main(args)
