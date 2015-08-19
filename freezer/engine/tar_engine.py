from freezer.engine import engine
from freezer import tar
import os
import subprocess
import logging
import sys
from freezer import streaming

class TarBackupEngine(engine.BackupEngine):

    def __init__(
            self, gnutar_path, compression_algo, dereference_symlink,
            exclude, main_storage, is_windows, open_ssl_path=None,
            encrypt_pass_file=None, dry_run=False):
        self.gnutar_path = gnutar_path
        self.compression_algo = compression_algo
        self.open_ssl_path = open_ssl_path
        self.encrypt_pass_file = encrypt_pass_file
        self.dereference_symlink = dereference_symlink
        self.exclude = exclude
        self._main_storage = main_storage
        self.is_windows = is_windows
        self.dry_run = dry_run

    @property
    def main_storage(self):
        """
        :rtype: freezer.storage.Storage
        :return:
        """
        return self._main_storage

    def post_backup(self, backup, manifest):
        self.main_storage.upload_meta_file(backup, manifest)

    def backup_stream(self, backup_path, data_queue, stop_queue, manifest_path,
                      chunk_size=1000000):
        tar_command = tar.TarCommandBuilder(
            self.gnutar_path, backup_path, self.compression_algo)
        if self.open_ssl_path:
            tar_command.set_encryption(self.open_ssl_path,
                                       self.encrypt_pass_file)
        tar_command.set_dereference(self.dereference_symlink)
        tar_command.set_exclude(self.exclude)
        tar_command.set_listed_incremental(manifest_path)

        # Set counters, index, limits and bufsize for subprocess
        file_read_limit = 0
        tar_chunk = b''

        tar_process = subprocess.Popen(
            tar_command.build(), stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, shell=True)
        # Iterate over tar process stdout

        for file_block in tar_process.stdout:
            tar_chunk += file_block
            file_read_limit += len(file_block)
            if file_read_limit >= chunk_size:
                if not stop_queue.empty():
                    return
                data_queue.put(streaming.Envelope.go(tar_chunk))
                tar_chunk = b''
                file_read_limit = 0

        if not stop_queue.empty():
            return
        if len(tar_chunk):
            data_queue.put(streaming.Envelope.go(tar_chunk))
        if not stop_queue.empty():
            return
        data_queue.put(streaming.Envelope.finish())

    def pre_restore(self, backup):
        pass

    def restore_stream(self, restore_path, data_queue, stop_queue):
        """

        :param restore_path:
        :type restore_path: str
        :param queue:
        :type queue: multiprocessing.Queue
        :return:
        """

        tar_command = tar.TarCommandRestoreBuilder(
            self.gnutar_path, restore_path, self.compression_algo)

        if self.open_ssl_path:
            tar_command.set_encryption(self.open_ssl_path,
                                       self.encrypt_pass_file)

        if self.dry_run:
            tar_command.set_dry_run()

        if self.is_windows:
            tar_command.set_windows()
            # on windows, chdir to restore path.
            os.chdir(restore_path)

        tar_cmd_proc = subprocess.Popen(
            tar_command.build(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, shell=True)
        if streaming.stop_thread(data_queue, stop_queue):
            return
        status, block = data_queue.get()

        while status != streaming.Envelope.STATUS_FINISH:
            tar_cmd_proc.stdin.write(block)
            if streaming.stop_thread(data_queue, stop_queue):
                return
            status, block = data_queue.get()

        tar_err = tar_cmd_proc.communicate()[1]

        if 'error' in tar_err.lower():
            logging.exception('[*] Restore error: {0}'.format(tar_err))
        sys.exit(1)

    def post_restore(self):
        pass
