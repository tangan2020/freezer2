import subprocess
import logging
import os

from freezer import storage
from freezer import utils


class LocalStorage(storage.Storage):

    def get_backups(self):
        pass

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

        :param path:
        :param hostname_backup_name:
        :param tar_builder:
        :type tar_builder: freezer.tar.TarCommandBuilder
        :param backup:
        :return:
        """
        current_backup = storage.Backup(hostname_backup_name,
                                        utils.DateTime.now().timestamp, 0)
        tar_builder.set_output_file("{0}/{1}".format(self.storage_directory,
                                                     current_backup.repr()))

        # Change che current working directory to op_dict.path_to_backup
        os.chdir(os.path.normpath(path.strip()))

        logging.info('[*] Changing current working directory to: {0}'
                     .format(path))
        logging.info('[*] Backup started for: {0}'.format(path))

        subprocess.check_output(tar_builder.build(), shell=True)

    def ready(self):
        return True

    def restore_from_date(self, hostname_backup_name, restore_timestamp, path,
                          tar_command):
        pass

    def remove_older_than(self, remove_older_timestamp, hostname_backup_name):
        pass

    def restore(self, backup, path, tar_command, level):
        pass
