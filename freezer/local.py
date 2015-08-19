"""
(c) Copyright 2014,2015 Hewlett-Packard Development Company, L.P.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

This product includes cryptographic software written by Eric Young
(eay@cryptsoft.com). This product includes software written by Tim
Hudson (tjh@cryptsoft.com).
"""

import os
import shutil
import io
import logging

from freezer import storage
from freezer import utils


class LocalStorage(storage.Storage):
    DEFAULT_CHUNK_SIZE = 20000000

    def __init__(self, storage_directory, work_dir):
        """
        :param storage_directory: directory of storage
        :type storage_directory: str
        :return:
        """
        self.storage_directory = storage_directory
        self.work_dir = work_dir

    def meta_file(self, backup):
        """
        :type backup: freezer.storage.Backup
        :param backup:
        :return:
        """
        utils.create_dir(self.work_dir)
        if backup.level == 0:
            return "{0}{1}{2}".format(self.work_dir, os.sep, backup.tar())
        meta_backup = backup.full_backup.increments[backup.level - 1]
        zero_backup = self._zero_backup_dir(backup)
        from_path = "{0}{1}{2}".format(zero_backup, os.sep, meta_backup.tar())
        to_path = "{0}{1}{2}".format(self.work_dir, os.sep, meta_backup.tar())
        if os.path.exists(to_path):
            os.remove(to_path)
        shutil.copyfile(from_path, to_path)
        return to_path

    def upload_meta_file(self, backup, meta_file):
        zero_backup = self._zero_backup_dir(backup)
        to_path = "{0}{1}{2}".format(zero_backup, os.sep, backup.tar())
        shutil.copyfile(meta_file, to_path)

    def prepare(self):
        utils.create_dir(self.storage_directory)

    def get_backups(self):
        backup_names = os.listdir(self.storage_directory)
        backups = []
        for backup_name in backup_names:
            backup_dir = self.storage_directory + "/" + backup_name
            timestamps = os.listdir(backup_dir)
            for timestamp in timestamps:
                increments = os.listdir(backup_dir + "/" + timestamp)
                backups.extend(storage.Backup.parse_backups(increments))
        return backups

    def info(self):
        pass

    def _backup_dir(self, backup):
        """
        :param backup:
        :type backup: freezer.storage.Backup
        :return:
        """
        return "{0}{1}{2}".format(self.storage_directory,
                                  os.sep,
                                  backup.hostname_backup_name)

    def backup_to_file_path(self, backup):
        return "{0}{1}{2}".format(self._zero_backup_dir(backup),
                                  os.sep, backup)

    def _zero_backup_dir(self, backup):
        """
        :param backup:
        :type backup: freezer.storage.Backup
        :return:
        """
        return "{0}{1}{2}".format(self._backup_dir(backup), os.sep,
                                  backup.timestamp)

    def is_ready(self):
        return os.path.isdir(self.storage_directory)

    def remove_backup(self, backup):
        """
        :type backup: freezer.storage.Backup
        :return:
        """
        shutil.rmtree(self._zero_backup_dir(backup))

    def backup_blocks(self, backup, chunk_size=DEFAULT_CHUNK_SIZE):
        filename = self.backup_to_file_path(backup)
        with io.open(filename, 'rb') as backup_file:
            yield backup_file.read(chunk_size)

    def write_backup(self, postman, backup, chunk_size=DEFAULT_CHUNK_SIZE):
        """
        Upload object on the remote swift server
        :type postman: freezer.streaming.PostMan
        :type backup: SwiftBackup
        """
        filename = self.backup_to_file_path(backup)
        logging.info("Local storage write backup enter")
        if backup.level == 0:
            os.makedirs(os.path.dirname(filename))
        with io.open(filename, 'wb', buffering=chunk_size) as b_file:
            logging.info("Local storage write backup getting chunk")
            for message in postman.messages():
                logging.info("Local storage write backup writing chunk")
                b_file.write(message)
                logging.info("Local storage write backup getting chunk")
            b_file.flush()
        logging.info("Local storage write backup successfully finished")
