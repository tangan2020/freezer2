import logging
from freezer import streaming


class BackupEngine(object):
    @property
    def main_storage(self):
        """
        :rtype: freezer.storage.Storage
        :return:
        """
        raise NotImplementedError("Should have implemented this")

    def backup_stream(self, backup_path, queue, manifest_path,
                      chunk_size=1000000):
        raise NotImplementedError("Should have implemented this")

    def backup(self, backup_path, backup, chunk_size=1000000):
        """
        Here we now location of all interesting artifacts like metadata
        Should return stream for storing data.
        :return: stream
        """
        manifest = self.main_storage.meta_file(backup)
        streaming.stream(
            streaming.Thread(self.backup_stream, kwargs={
                "backup_path": backup_path,
                "manifest_path": manifest,
                "chunk_size": chunk_size}),

            streaming.Thread(self.main_storage.write_backup, kwargs={
                "backup": backup,
                "chunk_size": chunk_size}))
        self.post_backup(backup, manifest)

    def post_backup(self, backup, manifest_file):
        """
        Uploading manifest, cleaning temporary files
        :return:
        """
        raise NotImplementedError("Should have implemented this")

    def pre_restore(self, backup):
        """
        :return:
        """
        raise NotImplementedError("Should have implemented this")

    def restore(self, backup, restore_path, chunk_size=1000000):
        """
        :type backup: freezer.storage.Backup
        """
        self.pre_restore()
        for level in range(0, backup.level + 1):
            b = backup.full_backup.increments[level]
            streaming.stream(
                streaming.Thread(self.main_storage.read_backup, kwargs={
                    "backup": backup,
                    "chunk_size": chunk_size}),
                streaming.Thread(self.restore_stream, args=(restore_path,)))
        self.post_restore()
        logging.info(
            '[*] Restore execution successfully executed \
             for backup name {0}'.format(backup.repr()))

    def restore_stream(self, restore_path, queue):
        """
        :param restore_path:
        :type restore_path: str
        :param queue:
        :type queue: multiprocessing.Queue
        :return:
        """
        raise NotImplementedError("Should have implemented this")

    def post_restore(self):
        """

        :return:
        """
        raise NotImplementedError("Should have implemented this")