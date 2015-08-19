from freezer.engine import engine
from freezer import tar
import os
import subprocess
import logging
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
        logging.info("Tar engine backup stream enter")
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
                    logging.info("Tar engine backup forced exit")
                    return
                logging.info("Tar engine backup put chunk")
                data_queue.put(streaming.Envelope.go(tar_chunk))
                tar_chunk = b''
                file_read_limit = 0

        if len(tar_chunk) and not stop_queue.empty():
            data_queue.put(streaming.Envelope.go(tar_chunk))
        if not stop_queue.empty():
            logging.info("Tar engine backup forced exit")
            return
        data_queue.put(streaming.Envelope.finish())
        logging.info("Tar engine backup successfully finished")

    def pre_restore(self, backup):
        pass

    def restore_stream(self, restore_path, data_queue, stop_queue):
        """

        :param restore_path:
        :type restore_path: str
        :param data_queue:
        :type data_queue: multiprocessing.Queue
        :param stop_queue:
        :type stop_queue: multiprocessing.Queue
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
            logging.info("Tar restore forced stopped")
            return
        logging.info("Tar restore getting chunk")
        status, block = data_queue.get()

        while status != streaming.Envelope.STATUS_FINISH:
            logging.info("Tar restore writing chunk")
            if tar_cmd_proc.poll() is not None:
                logging.info("Exception arrgh!")
            tar_cmd_proc.stdin.write(block)
            logging.info("Tar restore wrote chunk")
            if streaming.stop_thread(data_queue, stop_queue):
                logging.info("Tar restore forced stopped")
                return
            else:
                logging.info("Tar restore getting chunk")
                status, block = data_queue.get()
        logging.info("Tar restore successfully finished")
        # tar_err = tar_cmd_proc.communicate()[1]

        # if 'error' in tar_err.lower():
        #     logging.exception('[*] Restore error: {0}'.format(tar_err))

    def post_restore(self):
        pass
