#!/usr/bin/env python3
"""Restore the portable desktop configuration, optionally into a staging home."""
import argparse
from datetime import datetime
import filecmp
import os
from pathlib import Path
import shutil
import tempfile

SOURCE = Path(__file__).resolve().parent / "portable"


def restore(home, apply=False):
    backup = None
    for source in sorted(SOURCE.rglob("*")):
        if not source.is_file():
            continue
        relative = source.relative_to(SOURCE)
        destination = home / relative
        if destination.is_symlink() or destination.is_dir():
            raise RuntimeError(f"拒绝覆盖非普通文件: {destination}")
        exists = destination.exists()
        if exists and filecmp.cmp(source, destination, shallow=False):
            print(f"已一致    {relative}")
            continue
        print(f"{'更新' if exists else '恢复'}      {relative}")
        if not apply:
            continue
        if exists:
            if backup is None:
                backup_root = home / ".local/state/arch-dotfiles/backups"
                backup_root.mkdir(parents=True, exist_ok=True)
                backup = Path(tempfile.mkdtemp(prefix=datetime.now().strftime("%Y%m%d-%H%M%S-"), dir=backup_root))
            saved = backup / relative
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(destination, saved)
        destination.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix=".arch-dotfiles-", dir=destination.parent)
        os.close(fd)
        temporary = Path(name)
        try:
            shutil.copy2(source, temporary)
            os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)
    if backup:
        print(f"原配置备份: {backup}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path.home(), help="目标用户目录")
    parser.add_argument("--apply", action="store_true", help="实际写入文件（默认仅预览）")
    args = parser.parse_args()
    restore(args.home.expanduser().resolve(), args.apply)
