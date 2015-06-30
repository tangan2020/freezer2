from freezer.storages import storage
from freezer import utils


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

    def backup(self, path, hostname, backup_name, tar_builder, backup=None):
        pass

    def ready(self):
        pass

    def restore_from_date(self, hostname, backup_name, restore_timestamp, path,
                          tar_command):
        pass

    def remove_older_than(self, remove_older_timestamp, hostname, backup_name):
        pass

    def find(self, hostname, backup_name):
        pass

    def restore(self, backup, path, tar_command, level):
        pass
