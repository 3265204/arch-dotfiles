#!/usr/bin/env python3
"""Prepare an Arch/KDE user environment, with optional full desktop recovery."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from personal import ensure_offline

ROOT = Path(__file__).resolve().parent
WALLPAPER_REPO = "https://github.com/3265204/kde-wallpaper.git"
FIRST_LOGIN_UNIT = "arch-dotfiles-first-login.service"


def run(command, apply, cwd=None):
    print("+", " ".join(str(item) for item in command), flush=True)
    if apply:
        subprocess.run(command, check=True, cwd=cwd)


def package_names(file):
    return (ROOT / "packages" / file).read_text().splitlines()


def install_apps(apply):
    if not shutil.which("yay"):
        if apply:
            with tempfile.TemporaryDirectory(prefix="arch-dotfiles-yay-") as directory:
                source = Path(directory) / "yay"
                run(["git", "clone", "https://aur.archlinux.org/yay.git", str(source)], True)
                run(["makepkg", "-si"], True, cwd=source)
        else:
            print("+ git clone https://aur.archlinux.org/yay.git [temporary build directory]")
            print("+ makepkg -si [inside the yay directory]")
    run(["yay", "-S", "--needed", "--aur", *package_names("aur-apps.txt")], apply)


def write_generated(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and not path.is_symlink() and path.read_bytes() == content:
        return
    if path.is_symlink() or path.is_dir():
        raise RuntimeError(f"首次登录配置路径冲突: {path}")
    fd, name = tempfile.mkstemp(prefix=".first-login-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(content)
        os.chmod(name, 0o644)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def schedule_first_login(home, source, apply):
    print("计划在首次 Plasma 登录后自动启用壁纸服务。")
    if not apply:
        return
    unit_directory = home / ".config/systemd/user"
    unit = unit_directory / FIRST_LOGIN_UNIT
    wanted = unit_directory / "graphical-session.target.wants" / FIRST_LOGIN_UNIT
    expected_link = Path("..") / FIRST_LOGIN_UNIT
    if (wanted.exists() or wanted.is_symlink()) and (
        not wanted.is_symlink() or Path(os.readlink(wanted)) != expected_link
    ):
        raise RuntimeError(f"首次登录服务的启用路径冲突: {wanted}")
    write_generated(home / ".local/share/arch-dotfiles/first-login.py", (ROOT / "first_login.py").read_bytes())
    write_generated(home / ".config/arch-dotfiles/first-login.json", (
        json.dumps({"wallpaper_source": str(source)}, indent=2) + "\n"
    ).encode())
    write_generated(unit, b"""[Unit]
Description=Complete Arch Dotfiles desktop setup on first login
After=plasma-plasmashell.service
PartOf=graphical-session.target

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 %h/.local/share/arch-dotfiles/first-login.py
TimeoutStartSec=4min

[Install]
WantedBy=graphical-session.target
""")
    wanted.parent.mkdir(parents=True, exist_ok=True)
    if not wanted.is_symlink():
        wanted.symlink_to(expected_link)


def main(args):
    home = args.home.expanduser().resolve()
    if (args.personal or args.full) and args.apply:
        ensure_offline(home)
    if args.personal and not args.personal.is_file():
        raise FileNotFoundError(args.personal)

    if args.packages:
        packages = package_names("desktop.txt")
        if args.apps:
            packages += package_names("apps.txt")
        run(["sudo", "pacman", "-S", "--needed", *packages], args.apply)
    if args.apps:
        install_apps(args.apply)

    restore_command = [sys.executable, str(ROOT / "restore.py"), "--home", str(home)]
    if args.apply:
        restore_command.append("--apply")
    run(restore_command, True)

    source = None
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
        if args.plugin:
            command = [sys.executable, str(source / "install_plugin.py")]
            package = args.plugin_package
            if not package and args.personal:
                candidate = args.personal.parent / "packages/wallpaper-engine-kde-plugin-1.5-1-x86_64.pkg.tar.zst"
                if candidate.is_file():
                    package = candidate
            if package:
                command += ["--package", str(package)]
            if args.apply:
                command.append("--apply")
            run(command, args.apply)
        install = [sys.executable, str(source / "install.py"), "--home", str(home)]
        if args.apply:
            install.append("--apply")
        run(install, args.apply)

    if args.personal:
        command = [sys.executable, str(ROOT / "personal.py"), "restore", str(args.personal), "--home", str(home)]
        if args.apply:
            command.append("--apply")
        run(command, True)

    if args.first_login:
        schedule_first_login(home, source, args.apply)
    if args.full:
        # Enable at the next boot, without restarting networking or the current desktop.
        run(["sudo", "systemctl", "enable", "plasmalogin.service", "bluetooth.service", "avahi-daemon.service"], args.apply)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="执行，默认仅预览")
    parser.add_argument("--full", action="store_true", help="官方依赖、壁纸插件、桌面登录服务、首次登录自动启用")
    parser.add_argument("--apps", action="store_true", help="附加常用官方应用及 AUR 应用（保留包管理器交互）")
    parser.add_argument("--packages", action="store_true", help="安装桌面所需的官方软件包")
    parser.add_argument("--wallpaper", action="store_true", help="安装独立 KDE Wallpaper 项目")
    parser.add_argument("--plugin", action="store_true", help="安装官方发布的 Wallpaper Engine Arch 包")
    parser.add_argument("--plugin-package", type=Path, help="使用保存在恢复包旁的官方插件包")
    parser.add_argument("--first-login", action="store_true", help="首次登录自动启用壁纸服务")
    parser.add_argument("--wallpaper-source", type=Path, help="使用已存在的 KDE Wallpaper 本地仓库")
    parser.add_argument("--personal", type=Path, help="恢复个人离线恢复包")
    parser.add_argument("--home", type=Path, default=Path.home())
    args = parser.parse_args()
    if args.full:
        args.packages = args.wallpaper = args.plugin = args.first_login = True
    if args.apps:
        args.packages = True
    if args.plugin_package:
        args.plugin = True
    if args.wallpaper_source or args.plugin or args.first_login:
        args.wallpaper = True
    if (args.packages or args.plugin) and args.home.expanduser().resolve() != Path.home().resolve():
        parser.error("系统软件包安装只能用于当前用户目录")
    main(args)
