"""
Copyright 2014 Hewlett-Packard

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
"""

import os
import shutil
import io
import logging

from freezer import streaming
from freezer import storage
from freezer import utils


class LocalStorage(storage.Storage):

    def __init__(self, storage_directory, work_dir):
        """
        :param storage_directory: directory of storage
        :type storage_directory: str
        :return:
        """
        self.storage_directory = storage_directory
        self.work_dir = work_dir

    def meta_file(self, backup):
        """
        :type backup: freezer.storage.Backup
        :param backup:
        :return:
        """
        utils.create_dir(self.work_dir)
        if backup.level == 0:
            return "{0}{1}{2}".format(self.work_dir, os.sep, backup.tar())
        meta_backup = backup.full_backup.increments[backup.level - 1]
        zero_backup = self._zero_backup_dir(backup)
        from_path = "{0}{1}{2}".format(zero_backup, os.sep, meta_backup.tar())
        to_path = "{0}{1}{2}".format(self.work_dir, os.sep, meta_backup.tar())
        if os.path.exists(to_path):
            os.remove(to_path)
        shutil.copyfile(from_path, to_path)
        return to_path

    def upload_meta_file(self, backup, meta_file):
        zero_backup = self._zero_backup_dir(backup)
        to_path = "{0}{1}{2}".format(zero_backup, os.sep, backup.tar())
        shutil.copyfile(meta_file, to_path)

    def prepare(self):
        utils.create_dir(self.storage_directory)

    def get_backups(self):
        backup_names = os.listdir(self.storage_directory)
        backups = []
        for backup_name in backup_names:
            backup_dir = self.storage_directory + "/" + backup_name
            timestamps = os.listdir(backup_dir)
            for timestamp in timestamps:
                increments = os.listdir(backup_dir + "/" + timestamp)
                backups.extend(storage.Backup.parse_backups(increments))
        return backups

    def info(self):
        pass

    def _backup_dir(self, backup):
        """
        :param backup:
        :type backup: freezer.storage.Backup
        :return:
        """
        return "{0}{1}{2}".format(self.storage_directory,
                                  os.sep,
                                  backup.hostname_backup_name)

    def backup_to_file_path(self, backup):
        return "{0}{1}{2}".format(self._zero_backup_dir(backup),
                                  os.sep, backup)

    def _zero_backup_dir(self, backup):
        """
        :param backup:
        :type backup: freezer.storage.Backup
        :return:
        """
        return "{0}/{1}".format(self._backup_dir(backup.full_backup),
                                backup.full_backup.timestamp)

    def is_ready(self):
        return os.path.isdir(self.storage_directory)

    def remove_backup(self, backup):
        """
        :type backup: freezer.storage.Backup
        :return:
        """
        shutil.rmtree(self._zero_backup_dir(backup))

    def read_backup(self, data_queue, stop_queue, backup, chunk_size=100000):
        """
        :param data_queue:
        :type data_queue: multiprocessing.Queue
        :param backup:
        :type backup: freezer.storage.Backup
        :param chunk_size:
        :type chunk_size: int
        :return:
        """
        logging.info("Local storage read backup enter")

        filename = self.backup_to_file_path(backup)
        with io.open(filename, 'rb') as backup_file:
            logging.info("Local storage read backup reading chunk")
            data = backup_file.read(chunk_size)
            while data:
                if not stop_queue.empty():
                    logging.info("Local storage read backup forced stopped")
                    return
                logging.info("Local storage read backup putting chunk")
                data_queue.put(streaming.Envelope.go(data))
                logging.info("Local storage read backup reading chunk")
                data = backup_file.read(chunk_size)
            if not stop_queue.empty():
                logging.info("Local storage read backup forced stopped")
                return
            data_queue.put(streaming.Envelope.finish())
            logging.info("Local storage read backup successfully finished")

    def write_backup(self, data_queue, stop_queue, backup, chunk_size=10000):
        """
        Upload object on the remote swift server
        :type data_queue: multiprocessing.Queue
        :type backup: SwiftBackup
        """
        filename = self.backup_to_file_path(backup)
        logging.info("Local storage write backup enter")
        if backup.level == 0:
            os.makedirs(os.path.dirname(filename))
        with io.open(filename, 'wb', buffering=chunk_size) as b_file:
            logging.info("Local storage write backup file open")

            if streaming.stop_thread(data_queue, stop_queue):
                logging.info("Local storage write backup forced stopped")
                return

            logging.info("Local storage write backup getting chunk")
            status, block = data_queue.get()
            while status != streaming.Envelope.STATUS_FINISH:
                logging.info("Local storage write backup writing chunk")
                b_file.write(block)
                if streaming.stop_thread(data_queue, stop_queue):
                    logging.info("Local storage write backup forced stopped")
                    return
                logging.info("Local storage write backup getting chunk")
                status, block = data_queue.get()
        logging.info("Local storage write backup successfully finished")
