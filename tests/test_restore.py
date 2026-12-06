import contextlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import personal
import restore


class RecoveryTests(unittest.TestCase):
    def test_portable_install_and_backup(self):
        with tempfile.TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()):
            home = Path(directory)
            restore.restore(home)
            self.assertEqual(list(home.iterdir()), [])
            restore.restore(home, apply=True)
            source = restore.SOURCE / ".config/kdeglobals"
            target = home / ".config/kdeglobals"
            self.assertEqual(target.read_bytes(), source.read_bytes())
            target.write_text("previous")
            restore.restore(home, apply=True)
            backups = list((home / ".local/state/arch-dotfiles/backups").glob("*/.config/kdeglobals"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(), "previous")
            restore.restore(home, apply=True)
            self.assertEqual(len(list((home / ".local/state/arch-dotfiles/backups").iterdir())), 1)

    def test_personal_restore_on_changed_abi(self):
        with tempfile.TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()):
            root = Path(directory)
            home = root / "new-home"
            archive_path = root / "personal.tar.gz"
            old_environment = {"architecture": "x86_64", "packages": {"plasma-workspace": "old", "qt6-base": "old"}}
            new_environment = {"architecture": "x86_64", "packages": {"plasma-workspace": "new", "qt6-base": "new"}}
            layout = (
                "[Containments][1][Applets][2]\nplugin=local.desktop.calendaragenda\n"
                "[Containments][1][Applets][2][Configuration]\ncustom=old\n"
                "[Containments][1][Wallpaper]\nImage=file:///old-home/image.png\n"
            ).encode()
            with tarfile.open(archive_path, "w:gz") as archive:
                item = tarfile.TarInfo("files/" + personal.LAYOUT)
                item.size = len(layout)
                archive.addfile(item, io.BytesIO(layout))
                personal.add_json(archive, "manifest.json", {
                    "format": 1, "source_home": "/old-home", "environment": old_environment,
                    "paths": [personal.LAYOUT, personal.CALENDAR],
                })
            with patch.object(personal, "environment", return_value=new_environment):
                personal.restore_archive(archive_path, home, apply=True)
            result = (home / personal.LAYOUT).read_text()
            self.assertIn("plugin=org.kde.plasma.digitalclock", result)
            self.assertNotIn("local.desktop.calendaragenda", result)
            self.assertNotIn("custom=old", result)
            self.assertIn(str(home) + "/image.png", result)
            self.assertFalse((home / personal.CALENDAR).exists())

    def test_playlist_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            (home / ".config/wekde").mkdir(parents=True)
            (home / ".config/kde-wallpaper").mkdir(parents=True)
            (home / ".config/wekde/playlists.json").write_text(json.dumps({"playlists": [{"id": "one"}, {"id": "two"}]}))
            (home / personal.LAYOUT).write_text("ActivePlaylistId=two\n")
            (home / personal.SYNC_CONFIG).write_text('{"playlist_id":""}')
            self.assertEqual(personal.selected_playlist(home), "two")
            (home / personal.SYNC_CONFIG).write_text('{"playlist_id":"one"}')
            self.assertEqual(personal.selected_playlist(home), "one")


if __name__ == "__main__":
    unittest.main()
