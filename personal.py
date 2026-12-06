#!/usr/bin/env python3
"""Create and restore a local, personal KDE desktop recovery archive."""
import argparse
from datetime import datetime
import io
import json
import os
from pathlib import Path
import platform
import posixpath
import re
import shutil
import subprocess
import tarfile
import tempfile

# Explicit allowlist. Authentication stores, entire home directories, browser
# data, application caches and downloaded Steam Workshop content are excluded.
WETYPE_RUNTIME_PATHS = (
    ".local/lib/wetype-ime", ".local/lib/fcitx5/libfcitx5-wetype.so",
    ".local/bin/wetype-ime-engine", ".local/bin/wetype-demo",
    ".local/share/wetype-ime/tools", ".local/share/fcitx5/addon/wetype.conf",
    ".local/share/fcitx5/inputmethod/wetype-im.conf",
    ".local/share/applications/wetype-ime.desktop",
    ".config/systemd/user/wetype-sync.service", ".config/systemd/user/wetype-sync.timer",
    ".config/systemd/user/wetype-clipboard.service",
)
WETYPE_DATA_PATHS = (
    ".local/share/fcitx5/themes/vtype-rounded-dark",
    ".local/share/fcitx5/themes/vtype-rounded-light",
    ".local/share/wetype-ime/dict/userdict",
    ".local/share/wetype-ime/dict/user_dict",
    ".local/share/wetype-ime/common-phrases.bin",
)
PERSONAL_PATHS = (
    ".config/kdeglobals", ".config/kwinrc", ".config/kwinrulesrc",
    ".config/kglobalshortcutsrc", ".config/plasmarc", ".config/plasmashellrc",
    ".config/plasma-org.kde.plasma.desktop-appletsrc", ".config/kactivitymanagerdrc",
    ".config/powerdevilrc", ".config/plasmanotifyrc", ".config/kscreenlockerrc",
    ".config/plasma-localerc", ".config/dolphinrc", ".config/katerc",
    ".config/fcitx5/config", ".config/fcitx5/profile",
    ".config/fcitx5/conf/classicui.conf", ".config/fcitx5/conf/chttrans.conf",
    ".config/fcitx5/conf/pinyin.conf", ".config/fcitx5/conf/punctuation.conf",
    ".config/fcitx5/conf/wetype.conf",
    ".config/wekde/playlists.json", ".config/wekde/wallpaper",
    ".config/monet-wallpaper", ".config/kde-wallpaper/workshop-sync.json",
    ".local/share/color-schemes", ".local/share/fonts",
    ".local/share/icons/WhiteSur", ".local/share/icons/WhiteSur-dark",
    ".local/share/icons/WhiteSur-cursors",
    ".local/share/plasma/desktoptheme/WhiteSur-dark",
    ".local/share/plasma/desktoptheme/WhiteSur-Monet",
    ".local/share/plasma/look-and-feel/com.github.vinceliuice.WhiteSur-dark",
    ".local/share/aurorae/themes/WhiteSur-dark",
    ".local/share/aurorae/themes/WhiteSur-Monet",
    ".local/share/aurorae/themes/WhiteSur-Monet-Dynamic",
    ".local/share/plasma/plasmoids/local.desktop.calendaragenda",
    "Pictures/壁纸",
    *WETYPE_RUNTIME_PATHS, *WETYPE_DATA_PATHS,
)
CALENDAR = ".local/share/plasma/plasmoids/local.desktop.calendaragenda"
LAYOUT = ".config/plasma-org.kde.plasma.desktop-appletsrc"
SYNC_CONFIG = ".config/kde-wallpaper/workshop-sync.json"


def environment():
    versions = {}
    for pkg in ("plasma-workspace", "qt6-base", "fcitx5"):
        result = subprocess.run(["pacman", "-Q", pkg], capture_output=True, text=True)
        versions[pkg] = result.stdout.split(maxsplit=1)[1].strip() if result.returncode == 0 else None
    return {"architecture": platform.machine(), "packages": versions}


def selected_playlist(home):
    try:
        data = json.loads((home / ".config/wekde/playlists.json").read_text())
        playlists = [p["id"] for p in data.get("playlists", []) if p.get("id")]
        try:
            configured = json.loads((home / SYNC_CONFIG).read_text()).get("playlist_id")
            if configured in playlists:
                return configured
        except (OSError, ValueError, AttributeError):
            pass
        layout = (home / LAYOUT).read_text()
        active = {m for m in re.findall(r"(?m)^ActivePlaylistId=(.*)$", layout) if m in playlists}
        if len(active) == 1:
            return active.pop()
        if len(playlists) == 1:
            return playlists[0]
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return None


def archive_filter(member):
    # Keep only ordinary filesystem objects and links confined to the archive.
    if not (member.isreg() or member.isdir() or member.issym() or member.islnk()):
        return None
    if member.issym() or member.islnk():
        target = member.linkname
        if member.issym():
            target = posixpath.join(posixpath.dirname(member.name), target)
        if target.startswith("/") or not posixpath.normpath(target).startswith("files/"):
            return None
    return member


def add_json(archive, name, data):
    content = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
    info = tarfile.TarInfo(name)
    info.size = len(content)
    info.mode = 0o600
    archive.addfile(info, io.BytesIO(content))


def backup(output):
    home = Path.home()
    output = output.expanduser().resolve()
    if output.exists():
        raise FileExistsError(f"备份已存在: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    paths = [
        relative for relative in PERSONAL_PATHS
        if (home / relative).exists() and not (home / relative).is_symlink()
    ]
    playlist = selected_playlist(home)
    if playlist and SYNC_CONFIG in paths:
        paths.remove(SYNC_CONFIG)
    fd, name = tempfile.mkstemp(prefix=".desktop-backup-", dir=output.parent)
    os.close(fd)
    temporary = Path(name)
    try:
        with tarfile.open(temporary, "w:gz", compresslevel=3) as archive:
            for relative in paths:
                archive.add(home / relative, arcname=f"files/{relative}", filter=archive_filter)
            if playlist:
                add_json(archive, f"files/{SYNC_CONFIG}", {"playlist_id": playlist})
                paths.append(SYNC_CONFIG)
            add_json(archive, "manifest.json", {
                "format": 1,
                "created": datetime.now().isoformat(),
                "source_home": str(home),
                "environment": environment(),
                "paths": paths,
            })
        os.chmod(temporary, 0o600)
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"个人恢复包: {output} ({output.stat().st_size / 1024**2:.1f} MiB)")


def read_manifest(archive):
    member = archive.getmember("manifest.json")
    if not member.isreg() or member.size > 1024 * 1024:
        raise ValueError("无效清单")
    with archive.extractfile(member) as file:
        manifest = json.load(file)
    paths = manifest.get("paths")
    if manifest.get("format") != 1 or not isinstance(paths, list):
        raise ValueError("不支持的恢复包格式")
    if not all(isinstance(p, str) and p in PERSONAL_PATHS for p in paths) or len(set(paths)) != len(paths):
        raise ValueError("恢复包包含不允许的文件路径")
    source_home = manifest.get("source_home")
    if not isinstance(source_home, str) or not Path(source_home).is_absolute():
        raise ValueError("恢复包的原用户目录无效")
    return manifest


def ensure_offline(home):
    if home.resolve() == Path.home().resolve():
        result = subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "plasmashell"], capture_output=True)
        if result.returncode == 0:
            raise RuntimeError("请退出当前 Plasma 会话，从 TTY 恢复个人布局，以免桌面覆盖配置。")


def replace_calendar(text):
    """Use Plasma's built-in clock when the local calendar binary is incompatible."""
    sections = re.split(r"(?m)(^\[[^\n]+\]\s*\n)", text)
    roots = {
        sections[index].strip()
        for index in range(1, len(sections), 2)
        if re.search(r"(?m)^plugin=local\.desktop\.calendaragenda$", sections[index+1])
    }
    out = [sections[0]]
    for index in range(1, len(sections), 2):
        header, content = sections[index:index+2]
        group = header.strip()
        if any(group.startswith(root + "[") for root in roots):
            continue
        if group in roots:
            content = re.sub(r"(?m)^plugin=local\.desktop\.calendaragenda$", "plugin=org.kde.plasma.digitalclock", content)
        out.extend((header, content))
    return "".join(out)


def versions_match(old, new, packages):
    if not isinstance(old, dict) or old.get("architecture") != new.get("architecture"):
        return False
    previous = old.get("packages", {})
    current = new.get("packages", {})
    return all(current.get(name) and current.get(name) == previous.get(name) for name in packages)


def fallback_input_method(text):
    return re.sub(r"(?m)^(Name|DefaultIM)=wetype-im$", r"\1=pinyin", text)


def prepare_config(staged, relative, old_home, home, compatible, wetype_compatible):
    if not (relative.startswith(".config/") or relative == ".local/share/applications/wetype-ime.desktop"):
        return
    candidates = [staged] if staged.is_file() else list(staged.rglob("*"))
    for path in candidates:
        if not path.is_file() or path.is_symlink():
            continue
        try:
            text = path.read_text()
        except UnicodeError:
            continue
        updated = text.replace(old_home, str(home)) if old_home and old_home != str(home) else text
        if relative == LAYOUT and not compatible:
            updated = replace_calendar(updated)
        if relative == ".config/fcitx5/profile" and not wetype_compatible:
            updated = fallback_input_method(updated)
        if updated != text:
            path.write_text(updated, encoding="utf-8")


def restore_archive(path, home, apply=False):
    home = home.expanduser().resolve()
    if apply:
        ensure_offline(home)
    with tarfile.open(path, "r:gz") as archive:
        manifest = read_manifest(archive)
        previous_environment = manifest.get("environment")
        current_environment = environment()
        compatible = versions_match(previous_environment, current_environment, ("plasma-workspace", "qt6-base"))
        paths = manifest["paths"]
        runtime_present = all(p in paths for p in (".local/lib/fcitx5/libfcitx5-wetype.so", ".local/lib/wetype-ime", ".local/bin/wetype-ime-engine"))
        wetype_compatible = runtime_present and versions_match(previous_environment, current_environment, ("fcitx5", "qt6-base"))
        if any(p in paths for p in WETYPE_RUNTIME_PATHS) and not wetype_compatible:
            print("Fcitx5/Qt 版本或架构变化，保留个人词库与主题，暂用系统拼音，需重新安装 VType。")
            paths = [p for p in paths if p not in WETYPE_RUNTIME_PATHS]
        if not compatible and CALENDAR in paths:
            print("Plasma/Qt 版本或架构不同，日历二进制将跳过，面板使用内置时钟替代。")
            paths = [p for p in paths if p != CALENDAR]
        for relative in paths:
            print(f"恢复      {relative}")
        if not apply:
            return

        # tarfile's data filter blocks absolute paths and archive links that
        # escape the staging directory. Nothing is written directly to home.
        with tempfile.TemporaryDirectory(prefix="arch-personal-restore-") as directory:
            stage_root = Path(directory)
            archive.extractall(stage_root, filter="data")
            backup_root = home / ".local/state/arch-dotfiles/personal-backups"
            backup_root.mkdir(parents=True, exist_ok=True)
            saved_root = Path(tempfile.mkdtemp(prefix=datetime.now().strftime("%Y%m%d-%H%M%S-"), dir=backup_root))
            for relative in paths:
                source = stage_root / "files" / relative
                target = home / relative
                if not source.exists() or source.is_symlink():
                    raise ValueError(f"恢复包缺少普通文件或目录: {relative}")
                if not target.parent.resolve().is_relative_to(home):
                    raise ValueError(f"目标路径通过符号链接离开用户目录: {relative}")
                target.parent.mkdir(parents=True, exist_ok=True)
                backup_path = saved_root / relative
                exists = target.exists() or target.is_symlink()
                with tempfile.TemporaryDirectory(prefix=".arch-personal-", dir=target.parent) as temp:
                    staged = Path(temp) / "item"
                    if source.is_dir():
                        shutil.copytree(source, staged, symlinks=True)
                    else:
                        shutil.copy2(source, staged)
                    prepare_config(staged, relative, manifest.get("source_home"), home, compatible, wetype_compatible)
                    if exists:
                        backup_path.parent.mkdir(parents=True, exist_ok=True)
                        os.replace(target, backup_path)
                    try:
                        os.replace(staged, target)
                    except OSError:
                        if exists:
                            os.replace(backup_path, target)
                        raise
            print(f"原配置备份: {saved_root}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    save = sub.add_parser("backup", help="创建仅本地保存的恢复包")
    save.add_argument("archive", type=Path)
    restore = sub.add_parser("restore", help="恢复个人配置及主题")
    restore.add_argument("archive", type=Path)
    restore.add_argument("--home", type=Path, default=Path.home())
    restore.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if args.command == "backup":
        backup(args.archive)
    else:
        restore_archive(args.archive, args.home, args.apply)
