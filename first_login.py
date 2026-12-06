#!/usr/bin/env python3
"""Enable KDE Wallpaper automation once the first graphical session is ready."""
import json
from pathlib import Path
import subprocess
import sys
import time

HOME = Path.home()
CONFIG = HOME / ".config/arch-dotfiles/first-login.json"
UNIT = "arch-dotfiles-first-login.service"


def activate():
    config = json.loads(CONFIG.read_text())
    source = Path(config["wallpaper_source"])
    for _ in range(12):
        check = subprocess.run(
            [sys.executable, str(source / "doctor.py"), "--session"],
            capture_output=True, text=True, timeout=15,
        )
        if check.returncode == 0:
            subprocess.run([sys.executable, str(source / "install.py"), "--apply", "--enable"], check=True)
            subprocess.run(["systemctl", "--user", "disable", UNIT], check=True)
            print("首次登录恢复完成，壁纸服务已启用。", flush=True)
            return True
        time.sleep(5)
    print("Wallpaper Engine 会话尚未就绪。下次登录会重试；也可以手动启动首次登录服务。", flush=True)
    print(check.stdout, flush=True)
    return False


if __name__ == "__main__":
    raise SystemExit(0 if activate() else 1)
