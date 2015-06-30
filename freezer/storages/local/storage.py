import multiprocessing
from freezer.storages import storage
from freezer import utils
from freezer import tar

import logging
import os


class LocalStorage(storage.Storage):

    def __init__(self, storage_directory):
        """
        :param storage_directory: directory of storage
        :type storage_directory: str
        :return:
        """
        self.storage_directory = storage_directory
        utils.create_dir(storage_directory)

    def info(self):
        pass

    def backup(self, path, hostname_backup_name, tar_builder, backup=None):
        pass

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

    def _execute_tar_and_upload(self, path_to_backup, hostname,
                                backup_name, tar_command, level=0):
        # Initialize a Queue for a maximum of 2 items
        tar_backup_queue = multiprocessing.Queue(maxsize=2)

        # Change che current working directory to op_dict.path_to_backup
        os.chdir(os.path.normpath(path_to_backup.strip()))

        logging.info('[*] Changing current working directory to: {0} \
        '.format(path_to_backup))
        logging.info('[*] Backup started for: {0}'.format(path_to_backup))

        current_backup = LocalBackup(hostname, backup_name,
                                     utils.DateTime.now(), level)

        tar_backup_stream = multiprocessing.Process(
            target=tar.tar_backup, args=(path_to_backup,
                                         self.max_segment_size,
                                         tar_command,
                                         tar_backup_queue))

        tar_backup_stream.daemon = True
        tar_backup_stream.start()

        add_object_stream = multiprocessing.Process(
            target=self.add_object, args=(tar_backup_queue,
                                          current_backup.repr(),
                                          utils.DateTime.now()))
        add_object_stream.daemon = True
        add_object_stream.start()

        tar_backup_stream.join()
        tar_backup_queue.put(({False: False}))
        tar_backup_queue.close()
        add_object_stream.join()

        if add_object_stream.exitcode:
            raise Exception('failed to upload object to swift server')


class LocalBackup(storage.Backup):
    PATTERN = r'(.*)_(.*)_(\d+)_(\d+?)$'

    def __init__(self, hostname, backup_name,
                 timestamp, level, tar_meta=False):
        if not isinstance(level, int):
            raise ValueError("Level should have type int")
        self.hostname = hostname
        self.backup_name = backup_name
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
        return '_'.join([self.hostname, self.backup_name,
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
            self.hostname == other.hostname and \
            self.backup_name == other.backup_name and \
            self._timestamp == other.timestamp and \
            self.tar_meta == other.tar_meta and \
            self._level == other.level and \
            len(self.increments) == len(other.increments)
