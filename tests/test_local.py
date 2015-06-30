import unittest
import tempfile
import shutil
import sys

from freezer import local
from freezer import tar
from freezer import utils


class TestLocalStorage(unittest.TestCase):
    WORK_DIR_PREFIX = "freezer_test_work_dir"
    BACKUP_DIR_PREFIX = "freezer_test_backup_dir"
    FILES_DIR_PREFIX = "freezer_test_files_dir"
    DIR = "/tmp/"

    def create_content(self):
        f = open(self.files_dir + "/file_1", 'w')
        f.write("Hello World!\n")
        f.close()

    def setUp(self):
        self.temp = False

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
            shutil.rmtree(self.backup_dir)
            shutil.rmtree(self.files_dir)

    def test(self):
        tar_path = "gnutar" if sys.__dict__['platform'] != 'darwin' else "tar"

        builder = tar.TarCommandBuilder(tar_path)
        self.storage.backup(self.files_dir, "file_backup", builder)
        print self.work_dir
        print self.backup_dir
