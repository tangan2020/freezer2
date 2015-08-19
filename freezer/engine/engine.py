"""
(c) Copyright 2014,2015 Hewlett-Packard Development Company, L.P.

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
========================================================================

Freezer general utils functions
"""
import errno
import logging
import os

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
