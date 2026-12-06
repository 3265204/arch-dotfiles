#!/usr/bin/env python3
"""Export an allowlisted, portable subset of the current Arch/KDE setup."""
import re
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
SOURCE = Path.home()
DESTINATION = ROOT / "portable"

# Runtime state, display IDs, recent files, local paths, and personal identity
# are kept in the original local snapshot rather than in the portable export.
CONFIGS = {
    "kdeglobals": ("Colors:", "ColorEffects:", "WM", "KFileDialog Settings"),
    "kwinrc": ("Tiling",),
    "kwinrulesrc": (),
    "kglobalshortcutsrc": ("ActivityManager",),
    "plasmarc": ("Theme",),
    "plasmashellrc": ("ScreenConnectors", "PlasmaViews", "Containments"),
    "powerdevilrc": (),
    "plasmanotifyrc": (),
    "kscreenlockerrc": ("Greeter",),
    "plasma-localerc": (),
    "dolphinrc": ("KFileDialog Settings",),
    "katerc": ("MainWindow", "Recent Files", "KFileDialog Settings"),
    "fcitx5/config": (),
    "fcitx5/profile": (),
    "fcitx5/conf/classicui.conf": (),
    "fcitx5/conf/chttrans.conf": (),
    "fcitx5/conf/pinyin.conf": (),
    "fcitx5/conf/punctuation.conf": (),
}
PRIVATE_VALUE = re.compile(
    r'/home/[^/\s]+|/mnt/|/run/media/|file://|https?://|smb://|ssh://|'
    r'\b[\da-f]{8}-[\da-f]{4}-[\da-f]{4}-[\da-f]{4}-[\da-f]{12}\b|'
    r'\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b',
    re.IGNORECASE,
)
PRIVATE_KEY = re.compile(r"(?i)(token|secret|password|api[_-]?key|credential|cookie|lastvisited|recenturl)")


def sanitize_config(text, name, ignored_groups):
    out = []
    group = ""
    skip_group = False
    for line in text.splitlines():
        if line.startswith("["):
            group = line[1:].split("]", 1)[0]
            skip_group = any(group.startswith(prefix) for prefix in ignored_groups) or bool(PRIVATE_VALUE.search(line))
            if not skip_group:
                out.append(line)
            continue
        if skip_group or PRIVATE_VALUE.search(line):
            continue
        if "=" in line:
            key = line.split("=", 1)[0]
            if PRIVATE_KEY.search(key):
                continue
            if name == "kdeglobals" and group == "General" and key == "ColorScheme":
                line = "ColorScheme=BreezeDark"
            elif name == "kdeglobals" and key in {"ColorSchemeHash", "LookAndFeelPackage"}:
                continue
            elif name == "kdeglobals" and group == "Icons" and key == "Theme":
                line = "Theme=breeze-dark"
            elif name == "kwinrc" and group == "org.kde.kdecoration2" and key in {"library", "theme"}:
                continue
            elif name == "fcitx5/profile" and line in {"Name=wetype-im", "DefaultIM=wetype-im"}:
                line = key + "=pinyin"
            elif name == "fcitx5/conf/classicui.conf" and key in {"Theme", "DarkTheme"}:
                line = key + "=" + ("default-dark" if key == "DarkTheme" else "default")
        out.append(line)
    return "\n".join(out).strip() + "\n"


def export():
    for name, ignored in CONFIGS.items():
        source = SOURCE / ".config" / name
        if not source.is_file():
            print(f"缺少源文件，跳过: {name}")
            continue
        target = DESTINATION / ".config" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(sanitize_config(source.read_text(), name, ignored), encoding="utf-8")
    tool = SOURCE / ".local/bin/kde-app-open"
    if tool.is_file():
        destination = DESTINATION / ".local/bin/kde-app-open"
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tool, destination)
    packages = ROOT / "packages"
    packages.mkdir(exist_ok=True)
    for name, option in (("pacman-explicit.txt", "-Qqen"), ("foreign-explicit.txt", "-Qqem")):
        result = subprocess.run(["pacman", option], text=True, capture_output=True, check=True)
        (packages / name).write_text("\n".join(sorted(result.stdout.splitlines())) + "\n")
    print("已导出便携配置与官方/外部显式包清单。")


if __name__ == "__main__":
    export()
