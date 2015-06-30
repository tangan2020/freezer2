"""
Copyright 2014 Hewlett-Packard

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

import subprocess
import logging
import os
import shutil

from freezer import storage
from freezer import utils


class LocalStorage(storage.Storage):

    def prepare(self):
        utils.create_dir(self.storage_directory)

    def get_backups(self):
        backup_names = os.listdir(self.storage_directory)
        backups = []
        for backup_name in backup_names:
            backup_dir = self.storage_directory + "/" + backup_name
            timestamps = os.listdir(backup_dir)
            for timestamp in timestamps:
                backup = storage.Backup(backup_name, int(timestamp), 0)
                increments = os.listdir(backup_dir + "/" + timestamp)
                for increment_str in increments:
                    increment = storage.Backup.parse(increment_str)
                    if increment.level != 0:
                        backup.add_increment(increment)
                backups.append(backup)
        return backups

    def __init__(self, storage_directory, work_dir):
        """
        :param storage_directory: directory of storage
        :type storage_directory: str
        :return:
        """
        self.storage_directory = storage_directory
        self.work_dir = work_dir

    def info(self):
        pass

    def backup(self, path, hostname_backup_name, tar_builder,
               parent_backup=None):
        """
        Backup path
        storage_dir/backup_name/timestamp/backup_name_timestamps_level
        :param path:
        :param hostname_backup_name:
        :param tar_builder:
        :type tar_builder: freezer.tar.TarCommandBuilder
        :param parent_backup:
        :type parent_backup: freezer.storage.Backup
        :return:
        """
        new_backup = self._create_backup(hostname_backup_name, parent_backup)

        host_backups = "{0}/{1}".format(self.storage_directory,
                                        hostname_backup_name)
        utils.create_dir(host_backups)

        timestamp_dir = (parent_backup or new_backup).timestamp
        zero_backup = "{0}/{1}".format(host_backups, timestamp_dir)
        utils.create_dir(zero_backup)
        tar_builder.set_output_file("{0}/{1}".format(zero_backup,
                                                     new_backup.repr()))

        tar_incremental = "{0}/{1}".format(zero_backup, new_backup.tar())
        if parent_backup:
            shutil.copyfile("{0}/{1}".format(
                zero_backup, parent_backup.tar()), tar_incremental)

        tar_builder.set_listed_incremental(tar_incremental)
        # Change che current working directory to op_dict.path_to_backup
        os.chdir(os.path.normpath(path.strip()))

        logging.info('[*] Changing current working directory to: {0}'
                     .format(path))
        logging.info('[*] Backup started for: {0}'.format(path))

        subprocess.check_output(tar_builder.build(), shell=True)

    def is_ready(self):
        return os.path.isdir(self.storage_directory)

    def remove_older_than(self, remove_older_timestamp, hostname_backup_name):
        pass

    def restore(self, backup, path, tar_command, level):
        self._restore(backup, path, tar_command)
        for level in range(1, level + 1):
            self._restore(backup.increments[level], path, tar_command)

    def _restore(self, path, backup, tar_command):
        pass
