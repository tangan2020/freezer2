import subprocess
import logging
import os

from freezer import storage
from freezer import utils


class LocalStorage(storage.Storage):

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
        current_backup = LocalBackup(hostname_backup_name,
                                     utils.DateTime.now().timestamp, 0)
        tar_builder.set_output_file("{0}/{1}".format(self.storage_directory,
                                                     current_backup.repr()))

        # Change che current working directory to op_dict.path_to_backup
        os.chdir(os.path.normpath(path.strip()))

        logging.info('[*] Changing current working directory to: {0}'
                     .format(path))
        logging.info('[*] Backup started for: {0}'.format(path))

        tar_process = subprocess.check_output(tar_builder.build(), shell=True)
        print tar_process

    def ready(self):
        pass

    def restore_from_date(self, hostname_backup_name, restore_timestamp, path,
                          tar_command):
        pass

    def remove_older_than(self, remove_older_timestamp, hostname_backup_name):
        pass

    def find(self, hostname_backup_name):
        pass

    def restore(self, backup, path, tar_command, level):
        pass


class LocalBackup(storage.Backup):
    PATTERN = r'(.*)_(.*)_(\d+)_(\d+?)$'

    def __init__(self, hostname_backup_name,
                 timestamp, level, tar_meta=False):
        """

        :param hostname_backup_name:
        :param timestamp:
        :param level:
        :param tar_meta:
        :return:
        """
        if not isinstance(level, int):
            raise ValueError("Level should have type int")
        self.hostname_backup_name = hostname_backup_name
        self._timestamp = timestamp
        self.tar_meta = tar_meta
        self._level = level
        self._increments = {0: self}
        self._latest_update = self

    @property
    def timestamp(self):
        return self._timestamp

    @property
    def level(self):
        return self._level

    @property
    def increments(self):
        return self._increments

    @property
    def latest_update(self):
        return self._latest_update

    def tar(self):
        return "tar_metadata_{0}".format(self.repr())

    def add_increment(self, increment):
        if self.level != 0:
            raise ValueError("Can not add increment to increment")
        if increment.level == 0:
            raise ValueError("Can not add increment with level 0")
        self._increments[increment.level] = increment
        if self.latest_update.level <= increment.level:
            self._latest_update = increment

    def repr(self):
        return '_'.join([self.hostname_backup_name,
                         repr(self._timestamp), repr(self._level)])

    @staticmethod
    def parse(value):
        pass
        # match = re.search(self.PATTERN, value, re.I)
        # return SwiftBackup(match.group(1), match.group(2),
        #                    int(match.group(3)), int(match.group(4)))

    def __eq__(self, other):
        if self is other:
            return True
        return type(other) is type(self) and \
            self.hostname_backup_name == other.hostname_backup_name and \
            self._timestamp == other.timestamp and \
            self.tar_meta == other.tar_meta and \
            self._level == other.level and \
            len(self.increments) == len(other.increments)
