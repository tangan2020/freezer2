import unittest
import tempfile
import shutil

from freezer import local
from freezer import tar
from freezer import utils
import commons


class TestLocalStorage(unittest.TestCase):
    WORK_DIR_PREFIX = "freezer_test_work_dir"
    BACKUP_DIR_PREFIX = "freezer_test_backup_dir"
    FILES_DIR_PREFIX = "freezer_test_files_dir"
    DIR = "/tmp/"

    def create_content(self, file="file_1", text="Hello World!\n"):
        f = open(self.files_dir + "/" + file, 'w')
        f.write(text)
        f.close()

    def setUp(self):
        self.temp = True

        if self.temp:
            self.work_dir = tempfile.mkdtemp(
                dir=self.DIR, prefix=self.WORK_DIR_PREFIX)
            utils.create_dir(self.work_dir)
            self.backup_dir = tempfile.mkdtemp(
                dir=self.DIR, prefix=self.BACKUP_DIR_PREFIX)
            self.files_dir = tempfile.mkdtemp(
                dir=self.DIR, prefix=self.FILES_DIR_PREFIX)
        else:
            self.work_dir = self.DIR + self.WORK_DIR_PREFIX
            self.backup_dir = self.DIR + self.BACKUP_DIR_PREFIX
            self.files_dir = self.DIR + self.FILES_DIR_PREFIX
            utils.create_dir(self.work_dir)
            utils.create_dir(self.backup_dir)
            utils.create_dir(self.files_dir)

        self.create_content()
        self.storage = local.LocalStorage(self.backup_dir, self.work_dir)

    def tearDown(self):
        if self.temp:
            shutil.rmtree(self.work_dir)
            shutil.rmtree(self.files_dir)
            shutil.rmtree(self.backup_dir, ignore_errors=True)

    def remove_storage(self):
        shutil.rmtree(self.backup_dir)

    def test(self):
        builder = tar.TarCommandBuilder(commons.tar_path())
        self.storage.backup(self.files_dir, "file_backup", builder)
        print self.work_dir
        print self.backup_dir
        self.storage.get_backups()

    def test_is_ready(self):
        self.assertTrue(self.storage.is_ready())

    def test_prepare(self):
        self.assertTrue(self.storage.is_ready())
        self.remove_storage()
        self.assertFalse(self.storage.is_ready())
        self.storage.prepare()
        self.assertTrue(self.storage.is_ready())

    def test_get_backups(self):
        builder = tar.TarCommandBuilder(commons.tar_path())
        self.storage.backup(self.files_dir, "file_backup", builder)
        backups = self.storage.get_backups()
        self.assertEqual(len(backups), 1)

    def test_incremental_backup(self):
        builder = tar.TarCommandBuilder(commons.tar_path())
        self.storage.backup(self.files_dir, "file_backup", builder)
        backups = self.storage.get_backups()
        self.assertEqual(len(backups), 1)
        backup = backups[0]
        self.create_content("file2", "foo")
        self.storage.backup(self.files_dir, "file_backup", builder, backup)
        backup = self.storage.get_backups()[0]
