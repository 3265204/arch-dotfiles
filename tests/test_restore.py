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
import bootstrap
import first_login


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


    def test_first_login_is_scheduled_idempotently(self):
        with tempfile.TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()):
            home = Path(directory)
            source = home / "wallpaper"
            bootstrap.schedule_first_login(home, source, apply=False)
            self.assertEqual(list(home.iterdir()), [])
            bootstrap.schedule_first_login(home, source, apply=True)
            bootstrap.schedule_first_login(home, source, apply=True)
            unit = home / ".config/systemd/user/arch-dotfiles-first-login.service"
            link = unit.parent / "graphical-session.target.wants" / unit.name
            self.assertTrue(link.is_symlink())
            self.assertEqual(link.resolve(), unit)
            config = json.loads((home / ".config/arch-dotfiles/first-login.json").read_text())
            self.assertEqual(config["wallpaper_source"], str(source))

    def test_first_login_waits_then_activates_once(self):
        with tempfile.TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()):
            config = Path(directory) / "first-login.json"
            config.write_text(json.dumps({"wallpaper_source": str(Path(directory) / "wallpaper")}))
            from subprocess import CompletedProcess
            results = [CompletedProcess([], 1, stdout="waiting"), CompletedProcess([], 0, stdout="ready"),
                       CompletedProcess([], 0), CompletedProcess([], 0)]
            with patch.object(first_login, "CONFIG", config), patch.object(first_login.subprocess, "run", side_effect=results) as run, patch.object(first_login.time, "sleep"):
                self.assertTrue(first_login.activate())
            self.assertIn("--enable", run.call_args_list[2].args[0])
            self.assertEqual(run.call_args_list[3].args[0], ["systemctl", "--user", "disable", first_login.UNIT])

    def test_input_method_abi_and_fallback(self):
        old = {"architecture":"x86_64","packages":{"fcitx5":"5.1","qt6-base":"6.12","plasma-workspace":"6.8"}}
        new = {"architecture":"x86_64","packages":{"fcitx5":"5.2","qt6-base":"6.12","plasma-workspace":"6.8"}}
        self.assertTrue(personal.versions_match(old, new, ("plasma-workspace","qt6-base")))
        self.assertFalse(personal.versions_match(old, new, ("fcitx5","qt6-base")))
        self.assertEqual(personal.fallback_input_method("Name=wetype-im\nDefaultIM=wetype-im\n"), "Name=pinyin\nDefaultIM=pinyin\n")


if __name__ == "__main__":
    unittest.main()
