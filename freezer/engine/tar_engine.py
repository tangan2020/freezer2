import logging
import os
import subprocess

from freezer.engine import engine
from freezer import tar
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

    def backup_stream(self, backup_path, postman, manifest_path,
                      chunk_size=100000000):
        logging.info("Tar engine backup stream enter")
        tar_command = tar.TarCommandBuilder(
            self.gnutar_path, backup_path, self.compression_algo)
        if self.open_ssl_path:
            tar_command.set_encryption(self.open_ssl_path,
                                       self.encrypt_pass_file)
        tar_command.set_dereference(self.dereference_symlink)
        tar_command.set_exclude(self.exclude)
        tar_command.set_listed_incremental(manifest_path)

        command = tar_command.build()

        logging.info("Execution command: \n{}".format(command))

        tar_process = subprocess.Popen(
            command, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, shell=True)
        # Iterate over tar process stdout
        streaming.non_block(tar_process.stderr)
        while True:
            logging.info("Tar backup reading chunk")
            tar_chunk = tar_process.stdout.read(chunk_size)
            if tar_chunk == '':
                break
            try:
                if tar_process.stderr.read():
                    raise Exception("error during tar backup")
            except IOError:
                pass
            if len(tar_chunk):
                logging.info("Tar backup put chunk")
                postman.put(tar_chunk)
        postman.finish()
        logging.info("Tar engine backup successfully finished")

    def pre_restore(self, backup):
        pass

    def restore_stream(self, restore_path, postman):
        """
        :param restore_path:
        :type restore_path: str
        :param postman:
        :type postman: freezer.streaming.PostMan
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

        command = tar_command.build()
        logging.info("Execution command: \n{}".format(command))

        tar_process = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, shell=True)
        streaming.non_block(tar_process.stderr)

        for message in postman.messages():
            logging.info("Tar restore writing chunk")
            try:
                if tar_process.stderr.read():
                    raise Exception("error during tar restore")
            except IOError:
                pass
            tar_process.stdin.write(message)
            logging.info("Tar restore wrote chunk")
        logging.info("Tar restore successfully finished")

    def post_restore(self):
        pass
