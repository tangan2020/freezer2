import re


class Storage(object):
    """
    Manifest can be different for different types of storage.

    Each storage should have idea how to work with data.

    For example:
        Swift can create an empty file with metainformation or can
        create file with json (For example amount of information exceeds
        256 bytes (limit for metadata in Swift).

        FileSystem can create a file with information about descriptions,
        authors and etc.

        Amazon S3 can keep this information in its own manner.

    """

    def is_ready(self):
        raise NotImplementedError("Should have implemented this")

    def prepare(self):
        raise NotImplementedError("Should have implemented this")

    def find(self, hostname_backup_name):
        """
        Gets backups my backup_name and hostname
        :param hostname_backup_name:
        :rtype: list[Backup]
        :return: List of matched backups
        """
        return [b for b in self.get_backups()
                if b.hostname_backup_name == hostname_backup_name]

    def get_backups(self):
        raise NotImplementedError("Should have implemented this")

    def backup(self, path, hostname_backup_name, tar_builder, backup=None):
        """
        Implements backup of path directory.

        :type path: str
        :type hostname_backup_name: str
        :type tar_builder: freezer.tar.TarCommandBuilder
        :param backup: Can be None. Previous backup for incremental update.
        :type backup: Backup
        """
        raise NotImplementedError("Should have implemented this")

    def restore(self, backup, path, tar_command, level):
        raise NotImplementedError("Should have implemented this")

    def restore_from_date(self, hostname_backup_name, restore_timestamp,
                          path, tar_command):
        raise NotImplementedError("Should have implemented this")

    def remove_older_than(self, remove_older_timestamp, hostname_backup_name):
        raise NotImplementedError("Should have implemented this")

    def info(self):
        raise NotImplementedError("Should have implemented this")


class Backup:
    PATTERN = r'(.*)_(\d+)_(\d+?)$'

    def __init__(self, hostname_backup_name, timestamp, level, tar_meta=False):
        """

        :param hostname_backup_name:
        :param timestamp:
        :type timestamp: int
        :param level:
        :type level: int
        :param tar_meta: Is backup has or has not an attached meta
        tar file in storage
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
        """

        :param increment:
        :type increment: Backup
        :return:
        """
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
        """

        :param value:
        :type value: str
        :return:
        """
        match = re.search(Backup.PATTERN, value, re.I)
        if not match:
            raise ValueError("Cannot parse backup from string: " + value)
        return Backup(match.group(1), int(match.group(2)), int(match.group(3)))

    def __eq__(self, other):
        if self is other:
            return True
        return type(other) is type(self) and \
            self.hostname_backup_name == other.hostname_backup_name and \
            self._timestamp == other.timestamp and \
            self.tar_meta == other.tar_meta and \
            self._level == other.level and \
            len(self.increments) == len(other.increments)
