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

    def ready(self):
        raise NotImplementedError("Should have implemented this")

    def find(self, hostname, backup_name):
        """
        :rtype: list[Backup]
        """
        raise NotImplementedError("Should have implemented this")

    def backup(self, path, hostname, backup_name, tar_builder, backup=None):
        """
        Implements backup of path directory.

        :type path: str
        :type hostname: str
        :type backup_name: str
        :type tar_builder: freezer.tar.TarCommandBuilder
        :param backup: Can be None. Previous backup for incremental update.
        :type backup: Backup
        """
        raise NotImplementedError("Should have implemented this")

    def restore(self, backup, path, tar_command, level):
        raise NotImplementedError("Should have implemented this")

    def restore_from_date(self, hostname, backup_name, restore_timestamp,
                          path, tar_command):
        raise NotImplementedError("Should have implemented this")

    def remove_older_than(self, remove_older_timestamp, hostname, backup_name):
        raise NotImplementedError("Should have implemented this")

    def info(self):
        raise NotImplementedError("Should have implemented this")


class Backup(object):
    """
    Base class represents backups.
    We should use it instead of provide backups like a string in our code.
    Otherwise it will be dependant from format.
    """

    @property
    def timestamp(self):
        """
        :rtype: int
        :return:
        """
        raise NotImplementedError("Should have implemented this")

    @property
    def level(self):
        raise NotImplementedError("Should have implemented this")

    @property
    def repr(self):
        raise NotImplementedError("Should have implemented this")

    @property
    def latest_update(self):
        """
        :rtype: Backup
        :return:
        """
        raise NotImplementedError("Should have implemented this")

    @property
    def increments(self):
        """
        :rtype: dict[int, Backup]
        :return:
        """
        raise NotImplementedError("Should have implemented this")
