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
import stat
import paramiko
import logging

from freezer import storage
from freezer import utils
from freezer import streaming


class SshStorage(storage.Storage):
    """
    :type ssh: paramiko.SSHClient
    :type ftp: paramiko.SFTPClient
    """
    def __init__(self, storage_directory, work_dir,
                 ssh_key_path, remote_username, remote_ip):
        """
        :param storage_directory: directory of storage
        :type storage_directory: str
        :return:
        """
        self.ssh_key_path = ssh_key_path
        self.remote_username = remote_username
        self.remote_ip = remote_ip
        self.storage_directory = storage_directory
        self.work_dir = work_dir
        ssh = paramiko.SSHClient()
        # automatically add keys without requiring human intervention
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        ssh.connect(remote_ip, username=remote_username,
                    key_filename=ssh_key_path)
        self.ssh = ssh
        self.ftp = ssh.open_sftp()

    def prepare(self):
        if not self.is_ready():
            self.mkdir_p(self.storage_directory)

    def get_backups(self):
        backup_names = self.ftp.listdir(self.storage_directory)
        backups = []
        for backup_name in backup_names:
            backup_dir = self.storage_directory + "/" + backup_name
            timestamps = self.ftp.listdir(backup_dir)
            for timestamp in timestamps:
                increments = self.ftp.listdir(backup_dir + "/" + timestamp)
                backups.extend(storage.Backup.parse_backups(increments))
        return backups

    def info(self):
        pass

    def backup_dir(self, backup):
        return "{0}{1}{2}".format(self._zero_backup_dir(backup),
                                  os.sep, backup)

    def _backup_dir(self, backup):
        """
        :param backup:
        :type backup: freezer.storage.Backup
        :return:
        """
        return "{0}{1}{2}".format(self.storage_directory,
                                  os.sep,
                                  backup.hostname_backup_name)

    def _zero_backup_dir(self, backup):
        """
        :param backup:
        :type backup: freezer.storage.Backup
        :return:
        """
        return "{0}{1}{2}".format(self._backup_dir(backup.full_backup),
                                  os.sep,
                                  backup.full_backup.timestamp)

    def _is_dir(self, check_dir):
        return stat.S_IFMT(self.ftp.stat(check_dir).st_mode) == stat.S_IFDIR

    def rm(self, path):
        files = self.ftp.listdir(path=path)
        for f in files:
            filepath = os.path.join(path, f)
            if self._is_dir(filepath):
                self.rm(filepath)
            else:
                self.ftp.remove(filepath)
        self.ftp.rmdir(path)

    def is_ready(self):
        try:
            return self._is_dir(self.storage_directory)
        except IOError:
            return False

    def mkdir_p(self, remote_directory):
        """Change to this directory, recursively making new folders if needed.
        Returns True if any folders were created."""
        if remote_directory == '/':
            # absolute path so change directory to root
            self.ftp.chdir('/')
            return
        if remote_directory == '':
            # top-level relative directory must exist
            return
        try:
            self.ftp.chdir(remote_directory)  # sub-directory exists
        except IOError:
            dirname, basename = os.path.split(remote_directory.rstrip('/'))
            self.mkdir_p(dirname)  # make parent directories
            self.ftp.mkdir(basename)  # sub-directory missing, so created it
            self.ftp.chdir(basename)
            return True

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
        if backup.level != 0:
            if os.path.exists(to_path):
                os.remove(to_path)
            self.ftp.get(from_path, to_path)
        return to_path

    def upload_meta_file(self, backup, meta_file):
        zero_backup = self._zero_backup_dir(backup)
        to_path = "{0}{1}{2}".format(zero_backup, os.sep, backup.tar())
        logging.info("Ssh storage uploading {0} to {1}".format(meta_file,
                                                               to_path))
        self.ftp.put(meta_file, to_path)

    def remove_backup(self, backup):
        """
        :type backup: freezer.storage.Backup
        :return:
        """
        self.rm(self._zero_backup_dir(backup))

    def read_backup(self, data_queue, stop_queue, backup, chunk_size=10000):
        """
        :param data_queue:
        :type data_queue: multiprocessing.Queue
        :param backup:
        :type backup: freezer.storage.Backup
        :param chunk_size:
        :type chunk_size: int
        :return:
        """
        filename = self.backup_dir(backup)
        with self.ftp.open(filename, bufsize=chunk_size) as backup_file:
            data = backup_file.read(chunk_size)
            while data:
                if not stop_queue.empty():
                    return
                data_queue.put(streaming.Envelope.go(data))
                data = backup_file.read(chunk_size)
            if not stop_queue.empty():
                return
            data_queue.put(streaming.Envelope.finish())

    def write_backup(self, data_queue, stop_queue, backup, chunk_size=10000):
        """
        Upload object on the remote swift server
        :type data_queue: multiprocessing.Queue
        :type stop_queue: multiprocessing.Queue
        :type backup: SwiftBackup
        """
        filename = self.backup_dir(backup)
        self.mkdir_p(self._zero_backup_dir(backup))
        logging.info("SSH write backup enter")

        with self.ftp.open(filename, mode='wb', bufsize=chunk_size) as b_file:
            logging.info("SSH file open")
            if streaming.stop_thread(data_queue, stop_queue):
                logging.info("SSH write backup forced stopped")
                return
            logging.info("SSH write backup getting chunk")
            status, block = data_queue.get()
            while status != streaming.Envelope.STATUS_FINISH:
                logging.info("SSH write backup writing chunk")
                b_file.write(block)
                if streaming.stop_thread(data_queue, stop_queue):
                    logging.info("SSH write backup forced stopped")
                    return
                logging.info("SSH write backup getting chunk")
                status, block = data_queue.get()
        logging.info("SSH write backup successfully finished")

