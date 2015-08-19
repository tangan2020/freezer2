import logging
import os
import errno

from freezer import streaming


class BackupEngine(object):
    @property
    def main_storage(self):
        """
        :rtype: freezer.storage.Storage
        :return:
        """
        raise NotImplementedError("Should have implemented this")

    def backup_stream(self, postman, stop_queue, manifest_path,
                      chunk_size=1000000):
        """
        :param postman:
        :type postman: freezer.streaming.PostMan
        :param stop_queue:
        :param manifest_path:
        :param chunk_size:
        :return:
        """
        raise NotImplementedError("Should have implemented this")

    def backup(self, backup_path, backup, chunk_size=1000000):
        """
        Here we now location of all interesting artifacts like metadata
        Should return stream for storing data.
        :return: stream
        """
        manifest = self.main_storage.meta_file(backup)
        streaming.stream(
            self.backup_stream,
            {"backup_path": backup_path, "manifest_path": manifest,
             "chunk_size": chunk_size},
            self.main_storage.write_backup,
            {"backup": backup, "chunk_size": chunk_size})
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
        self.pre_restore(backup)
        logging.info("Creation restore path: {0}".format(restore_path))
        try:
            os.makedirs(restore_path)
        except OSError as exc:
            if exc.errno == errno.EEXIST and os.path.isdir(restore_path):
                pass
            else:
                raise
        logging.info("Creation restore path completed")

        for level in range(0, backup.level + 1):
            b = backup.full_backup.increments[level]
            streaming.stream(
                self.main_storage.read_backup,
                {"backup": b, "chunk_size": chunk_size},
                self.restore_stream, {"restore_path": restore_path})
        self.post_restore()
        logging.info(
            '[*] Restore execution successfully executed \
             for backup name {0}'.format(backup))

    def restore_stream(self, restore_path, postman):
        """
        :param restore_path:
        :type restore_path: str
        :param postman:
        :type postman: freezer.streaming.PostMan
        :return:
        """
        raise NotImplementedError("Should have implemented this")

    def post_restore(self):
        """

        :return:
        """
        raise NotImplementedError("Should have implemented this")
