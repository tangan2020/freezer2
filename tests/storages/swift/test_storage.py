import unittest
from freezer.storages.swift import storage


class TestSwiftStorage(unittest.TestCase):

    def setUp(self):
        self.files = [
            {"name": "tar_metadata_hostname_backup_1000_0"},
            {"name": "hostname_backup_1000_0"},
        ]

        self.increments = [
            {"name": "tar_metadata_hostname_backup_1000_0"},
            {"name": "hostname_backup_1000_0"},
            {"name": "tar_metadata_hostname_backup_2000_1"},
            {"name": "hostname_backup_2000_1"},
        ]

        self.cycles_increments = [
            {"name": "tar_metadata_hostname_backup_1000_0"},
            {"name": "hostname_backup_1000_0"},
            {"name": "tar_metadata_hostname_backup_2000_1"},
            {"name": "hostname_backup_2000_1"},
            {"name": "tar_metadata_hostname_backup_3000_0"},
            {"name": "hostname_backup_3000_0"},
            {"name": "tar_metadata_hostname_backup_4000_1"},
            {"name": "hostname_backup_4000_1"},
        ]

        self.backup = \
            storage.SwiftBackup("hostname", "backup", 1000, 0, True)
        self.backup_2 = \
            storage.SwiftBackup("hostname", "backup", 3000, 0, True)
        self.increment = \
            storage.SwiftBackup("hostname", "backup", 2000, 1, True)
        self.increment_2 = \
            storage.SwiftBackup("hostname", "backup", 4000, 1, True)

    def test__get_backups(self):
        backups = storage.SwiftStorage._get_backups(self.files)
        self.assertEqual(len(backups), 1)
        backup = backups[0]
        self.assertEqual(backup, self.backup)

    def test__get_backups_with_tar_only(self):
        backups = storage.SwiftStorage._get_backups(
            [{"name": "tar_metadata_hostname_backup_1000_0"}])
        self.assertEqual(len(backups), 0)

    def test__get_backups_without_tar(self):
        backups = storage.SwiftStorage._get_backups(
            [{"name": "hostname_backup_1000_0"}])
        self.assertEqual(len(backups), 1)
        self.backup.tar_meta = False
        backup = backups[0]
        self.assertEqual(backup, self.backup)

    def test__get_backups_increment(self):
        backups = storage.SwiftStorage._get_backups(self.increments)
        self.assertEqual(len(backups), 1)
        self.backup.add_increment(self.increment)
        backup = backups[0]
        self.assertEqual(backup, self.backup)

    def test__get_backups_increments(self):
        backups = storage.SwiftStorage._get_backups(self.cycles_increments)
        self.assertEqual(len(backups), 2)
        self.backup.add_increment(self.increment)
        self.backup_2.add_increment(self.increment_2)
        self.assertEqual(backups[0], self.backup)
        self.assertEqual(backups[1], self.backup_2)
