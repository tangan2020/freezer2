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
import logging
import os
import subprocess
import threading
import time

from freezer.engine import engine
from freezer import tar
from freezer import streaming


class TarBackupEngine(engine.BackupEngine):
    DEFAULT_CHUNK_SIZE = 20000000

    def __init__(
            self, gnutar_path, compression_algo, dereference_symlink,
            exclude, main_storage, is_windows, open_ssl_path=None,
            encrypt_pass_file=None, dry_run=False,
            chunk_size=DEFAULT_CHUNK_SIZE):
        self.gnutar_path = gnutar_path
        self.compression_algo = compression_algo
        self.open_ssl_path = open_ssl_path
        self.encrypt_pass_file = encrypt_pass_file
        self.dereference_symlink = dereference_symlink
        self.exclude = exclude
        self._main_storage = main_storage
        self.is_windows = is_windows
        self.dry_run = dry_run
        self.chunk_size = chunk_size

    @property
    def main_storage(self):
        """
        :rtype: freezer.storage.Storage
        :return:
        """
        return self._main_storage

    def reader(self, rich_queue, command):
        """
        :param rich_queue:
        :type rich_queue: freezer.streaming.RichQueue
        :type
        :return:
        """
        tar_process = subprocess.Popen(command, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, shell=True)

        while True:
            tar_chunk = tar_process.stdout.read(self.chunk_size)
            if tar_chunk == '':
                break
            if tar_chunk:
                rich_queue.put(tar_chunk)
        logging.info("reader finished")
        rich_queue.finish()

    def post_backup(self, backup, manifest):
        self.main_storage.upload_meta_file(backup, manifest)

    def backup_data(self, backup_path, manifest_path):
        logging.info("Tar engine backup stream enter")
        tar_command = tar.TarCommandBuilder(
            self.gnutar_path, backup_path, self.compression_algo,
            self.is_windows)
        if self.open_ssl_path:
            tar_command.set_encryption(self.open_ssl_path,
                                       self.encrypt_pass_file)
        if self.dereference_symlink:
            tar_command.set_dereference(self.dereference_symlink)
        tar_command.set_exclude(self.exclude)
        tar_command.set_listed_incremental(manifest_path)

        command = tar_command.build()

        logging.info("Execution command: \n{}".format(command))

        tar_queue = streaming.RichQueue()
        reader = threading.Thread(target=self.reader,
                                  args=(tar_queue, command))
        reader.daemon = True
        reader.start()
        while tar_queue.has_more():
            try:
                yield tar_queue.get()
            except streaming.Wait:
                pass
        logging.info("Tar engine streaming end")

    def restore_stream(self, restore_path, rich_queue):
        """
        :param restore_path:
        :type restore_path: str
        :param rich_queue:
        :type rich_queue: freezer.streaming.RichQueue
        :return:
        """

        tar_command = tar.TarCommandRestoreBuilder(
            self.gnutar_path, restore_path, self.compression_algo,
            self.is_windows)

        if self.open_ssl_path:
            tar_command.set_encryption(self.open_ssl_path,
                                       self.encrypt_pass_file)

        if self.dry_run:
            tar_command.set_dry_run()

        command = tar_command.build()
        logging.info("Execution restore command: \n{}".format(command))

        tar_process = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, shell=True)
        if self.is_windows:
            # on windows, chdir to restore path.
            os.chdir(restore_path)
        else:
            streaming.non_block(tar_process.stdin)

        for message in rich_queue.get_messages():
            logging.info("Write next chunk to tar stdin")
            success = False
            while not success and not rich_queue.is_force_stop and \
                    not tar_process.poll():
                try:
                    tar_process.stdin.write(message)
                    success = True
                except IOError:
                    if not rich_queue.is_force_stop and not tar_process.poll():
                        time.sleep(1)

        tar_out, tar_err = tar_process.communicate()
        if tar_err:
            logging.exception('[*] Restore error: {0}'.format(tar_err))
            rich_queue.force_stop()
            raise Exception('[*] Restore error: {0}'.format(tar_err))
