import subprocess
import logging
import os

from freezer import storage
from freezer import utils


class LocalStorage(storage.Storage):

    def prepare(self):
        pass

    def get_backups(self):
        print os.listdir(self.storage_directory)

    def __init__(self, storage_directory, work_dir):
        """
        :param storage_directory: directory of storage
        :type storage_directory: str
        :return:
        """
        self.storage_directory = storage_directory
        self.work_dir = work_dir
        utils.create_dir(storage_directory)

    def info(self):
        pass

    def backup(self, path, hostname_backup_name, tar_builder, backup=None):
        """
        Backup path
        storage_dir/backup_name/timestamp/backup_name_timestamps_level
        :param path:
        :param hostname_backup_name:
        :param tar_builder:
        :type tar_builder: freezer.tar.TarCommandBuilder
        :param backup:
        :type backup: freezer.storage.Backup
        :return:
        """
        current_backup = storage.Backup(hostname_backup_name,
                                        utils.DateTime.now().timestamp, 0)

        host_backups = "{0}/{1}".format(self.storage_directory,
                                        hostname_backup_name)
        utils.create_dir(host_backups)

        timestamp_dir = (backup or current_backup).timestamp
        zero_backup = "{0}/{1}".format(host_backups, timestamp_dir)
        utils.create_dir(zero_backup)

        # Change che current working directory to op_dict.path_to_backup
        os.chdir(os.path.normpath(path.strip()))

        logging.info('[*] Changing current working directory to: {0}'
                     .format(path))
        logging.info('[*] Backup started for: {0}'.format(path))

        subprocess.check_output(tar_builder.build(), shell=True)

    def is_ready(self):
        return True

    def restore_from_date(self, hostname_backup_name, restore_timestamp, path,
                          tar_command):
        pass

    def remove_older_than(self, remove_older_timestamp, hostname_backup_name):
        pass

    def restore(self, backup, path, tar_command, level):
        pass
