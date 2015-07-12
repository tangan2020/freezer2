"""Freezer rsync.py related tests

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

"""

from commons import *
from freezer import rsync

import os
import logging
import subprocess
import pytest
import time

import stat
import zlib
import re
import shutil
import cStringIO


class TestRsync:

    def test_make_reg_file(self, monkeypatch):

        fakelogging = FakeLogging()
        fakemultiprocessing = FakeMultiProcessing1()
        backup_pipe_read = backup_pipe_write = fakemultiprocessing.Pipe()
        fakezlib = FakeZlib()

        monkeypatch.setattr(logging, 'critical', fakelogging.critical)
        monkeypatch.setattr(logging, 'warning', fakelogging.warning)
        monkeypatch.setattr(logging, 'exception', fakelogging.exception)
        monkeypatch.setattr(logging, 'error', fakelogging.error)

        size = 10
        data_chunk = 'aaaaaaaaaaaaaaaaaaaaaaaaa'
        file_path = '/tmp/freezer_test_make_reg_file-{}'.format(int(time.time()))
        flushed = False
        level_id = 0

        assert len(rsync.make_reg_file(
            size, file_path, backup_pipe_read, data_chunk,
            fakezlib, flushed, level_id)) > 0
        os.unlink(file_path)

        size = 10
        data_chunk = 'aa'
        file_path = '/tmp/freezer_test_make_reg_file-{}'.format(int(time.time()))
        flushed = False
        level_id = 1

        assert len(rsync.make_reg_file(
            size, file_path, backup_pipe_read, data_chunk,
            fakezlib, flushed, level_id)) == 2

        try:
            os.unlink(file_path)
        except (OSError, IOError):
            pass

    def test_set_inode(self, monkeypatch):

        fakeos = Os()
        uname = 'root'
        gname = 'root'
        mtime = 1234567890
        file_path = '/tmp/freezer_test_make_reg_file-{}'.format(
            int(time.time()))
        open(file_path, 'w').close()
        monkeypatch.setattr(os, 'chown', fakeos.chown)
        assert rsync.set_inode(uname, gname, mtime, file_path) is None
        os.unlink(file_path)

        uname = 'root'
        gname = 'root'
        mtime = 123456789
        file_path = ''
        pytest.raises(Exception, rsync.set_inode,
                      uname, gname, mtime, file_path)

    def test_get_file_type(self):

        file_path = '/tmp/freezer_test_make_reg_file-{}'.format(
            int(time.time()))
        link_to_file_path = '{}-link'.format(file_path)

        open(file_path, 'w').close()
        file_mode = os.stat(file_path)[stat.ST_MODE]
        assert rsync.get_file_type(file_mode, file_path)[0] == 'r'
        os.unlink(file_path)

        os.makedirs(file_path)
        file_mode = os.stat(file_path)[stat.ST_MODE]
        assert rsync.get_file_type(file_mode, file_path)[0] == 'd'
        shutil.rmtree(file_path)

        open(file_path, 'w').close()
        os.symlink(file_path, link_to_file_path)
        file_mode = os.lstat(link_to_file_path)[stat.ST_MODE]
        file_type = rsync.get_file_type(file_mode, link_to_file_path)
        assert file_type[0] == 'l'
        assert type(file_type[1]) == str
        os.unlink(file_path)

        file_mode = 0600
        file_type = rsync.get_file_type(file_mode, file_path)
        assert file_type[0] == 'u'

        file_mode = stat.S_IFBLK + 0600
        file_type = rsync.get_file_type(file_mode, file_path)
        assert file_type[0] == 'b'

        file_mode = stat.S_IFCHR + 0600
        file_type = rsync.get_file_type(file_mode, file_path)
        assert file_type[0] == 'c'

        file_mode = stat.S_IFIFO + 0600
        file_type = rsync.get_file_type(file_mode, file_path)
        assert file_type[0] == 'p'

        file_mode = stat.S_IFSOCK + 0600
        file_type = rsync.get_file_type(file_mode, file_path)
        assert file_type[0] == 's'

        os.unlink(link_to_file_path)

    def test_rsync_backup(self, monkeypatch):

        fakelogging = FakeLogging()
        monkeypatch.setattr(logging, 'critical', fakelogging.critical)
        monkeypatch.setattr(logging, 'warning', fakelogging.warning)
        monkeypatch.setattr(logging, 'exception', fakelogging.exception)
        monkeypatch.setattr(logging, 'error', fakelogging.error)

        # TEST 1
        #remote_manifest_meta = {'files': {}}
        time_stamp = str(time.time())
        backup_dir = '/tmp/freezer-test-backup-{0}/'.format(time_stamp)
        new_rsync_meta_file_name = ('metadata_rsync_test-host_backupname-test'
                                    '_{}_0'.format(time_stamp))

        backup_opt = BackupOpt1()
        gen_backup_files(backup_dir, time_stamp)
        backup_queue = multiprocessing.Queue()

        write_backup_proc = multiprocessing.Process(
            target=write_backup_to_disk, args=(backup_dir, time_stamp, backup_queue))
        write_backup_proc.daemon = True
        write_backup_proc.start()
        time.sleep(2)

        #write_backup_to_disk(backup_dir, time_stamp, backup_queue)
        single_file = '{}{}'.format(backup_dir, FILE_NAMES[0])
        backup_opt.path_to_backup = single_file
        backup_opt.max_segment_size = 64

        assert rsync.rsync_backup(
            backup_opt, backup_queue,
            new_rsync_meta_file_name, {}) is None

        #write_backup_to_disk(backup_dir, time_stamp, backup_queue)
        backup_queue.close()
        write_backup_proc.join()

        try:
            shutil.rmtree(backup_dir)
        except (IOError, OSError):
            pass

        # TEST 2
        time_stamp = str(time.time())
        backup_dir = '/tmp/freezer-test-backup-{0}/'.format(time_stamp)
        gen_backup_files(backup_dir, time_stamp)
        backup_queue = multiprocessing.Queue()

        write_backup_proc = multiprocessing.Process(
            target=write_backup_to_disk, args=(backup_dir, time_stamp, backup_queue))
        write_backup_proc.daemon = True
        write_backup_proc.start()
        time.sleep(2)

        single_file = '{}{}'.format(backup_dir, FILE_NAMES[1])
        backup_opt.path_to_backup = single_file
        backup_opt.max_segment_size = 64

        assert rsync.rsync_backup(
            backup_opt, backup_queue,
            new_rsync_meta_file_name, {}) is None
        #write_backup_to_disk(backup_dir, time_stamp, backup_queue)

        write_backup_proc.join()

        try:
            shutil.rmtree(backup_dir)
        except (IOError, OSError):
            pass

        # TEST 3
        remote_manifest_meta = {'files': {}}
        time_stamp = str(time.time())
        backup_dir = '/tmp/freezer-test-backup-{0}/'.format(time_stamp)
        new_rsync_meta_file_name = ('metadata_rsync_test-host_backupname-test'
                                    '_{}_0'.format(time_stamp))
        gen_backup_files(backup_dir, time_stamp)
        backup_queue = multiprocessing.Queue()

        write_backup_proc = multiprocessing.Process(
            target=write_backup_to_disk, args=(backup_dir, time_stamp, backup_queue))
        write_backup_proc.daemon = True
        write_backup_proc.start()

        time.sleep(2)
        backup_opt.path_to_backup = backup_dir
        backup_opt.max_segment_size = 64
        assert rsync.rsync_backup(
            backup_opt, backup_queue,
            new_rsync_meta_file_name, {}) is None
        backup_queue.close()
        write_backup_proc.join()
        try:
            shutil.rmtree(backup_dir)
        except (IOError, OSError):
            pass

        # TEST 4
        time_stamp = str(time.time())
        backup_dir = '/tmp/freezer-test-backup-{0}/'.format(time_stamp)
        gen_backup_files(backup_dir, time_stamp)
        backup_queue = multiprocessing.Queue()

        write_backup_proc = multiprocessing.Process(
            target=write_backup_to_disk, args=(backup_dir, time_stamp, backup_queue))
        write_backup_proc.daemon = True
        write_backup_proc.start()
        time.sleep(2)

        single_file = '{}{}'.format(backup_dir, FILE_NAMES[7])
        backup_opt.path_to_backup = single_file
        backup_opt.max_segment_size = 64

        assert rsync.rsync_backup(
            backup_opt, backup_queue,
            new_rsync_meta_file_name, {}) is None
        #write_backup_to_disk(backup_dir, time_stamp, backup_queue)

        write_backup_proc.join()

        try:
            shutil.rmtree(backup_dir)
        except (IOError, OSError):
            pass

    def test_rsync_restore(self, monkeypatch):

        fakelogging = FakeLogging()
        monkeypatch.setattr(logging, 'critical', fakelogging.critical)
        monkeypatch.setattr(logging, 'warning', fakelogging.warning)
        monkeypatch.setattr(logging, 'exception', fakelogging.exception)
        monkeypatch.setattr(logging, 'error', fakelogging.error)
        backup_opt = BackupOpt1()

        # Generate backup files
        remote_manifest_meta = {'files': {}}
        time_stamp = str(time.time())
        backup_dir = '/tmp/freezer-test-restore-{}/'.format(time_stamp)
        new_rsync_meta_file_name = 'metadata_rsync_test-host_backupname-test_{}_0'.format(time_stamp)
        gen_backup_files(backup_dir, time_stamp)

        restore_queue = multiprocessing.Queue()

        write_backup_proc = multiprocessing.Process(
            target=write_backup_to_disk, args=(backup_dir, time_stamp, restore_queue))
        write_backup_proc.daemon = True
        write_backup_proc.start()
        backup_opt.path_to_backup = backup_dir
        backup_opt.max_segment_size = 64

        assert rsync.rsync_backup(
            backup_opt, restore_queue,
            new_rsync_meta_file_name, {}) is None

        write_backup_proc.join()

        # Execute restore of the data previously created
        read_pipe, write_pipe = multiprocessing.Pipe(True)
        restore_abs_path = '{}/restore'.format(backup_dir)
        os.makedirs(restore_abs_path)
        read_backup_proc = multiprocessing.Process(
            target=read_backup_from_disk, args=(backup_dir, time_stamp, write_pipe))
        read_backup_proc.daemon = True
        read_backup_proc.start()
        write_pipe.close()
        current_backup_name = 'rsync_hostname_backup-name_1234567890_0'

        assert rsync.rsync_restore(
            restore_abs_path, read_pipe, current_backup_name, dry_run=False) is None
        read_pipe.close()
        restore_queue.close()
        read_backup_proc.join()

        # TEST 3
        assert rsync.rsync_restore(
            restore_abs_path, read_pipe,
            current_backup_name, dry_run=True) is True

        # TEST 4
        restore_abs_path = '/tmp/non-existant-file-test'
        assert pytest.raises(
            ValueError, rsync.rsync_restore, restore_abs_path,
            read_pipe, current_backup_name, dry_run=False)

        try:
            shutil.rmtree(backup_dir)
        except (IOError, OSError):
            pass

    def test_gen_file_header(self):

        inode_bin_str = (
            b'{}\00{}\00{}\00{}\00{}'
            b'\00{}\00{}\00{}\00{}\00{}'
            b'\00{}\00{}\00{}\00{}\00{}').format(
                2, 0666, 0, 0, 112, 123456789,
                123456789, 'root', 'root',
                'r', '', 123456789, 2, 0, 0)

        str_out = rsync.gen_file_header(
            '/tmp/test-backup-file', inode_bin_str)
        assert type(str_out) == str

    def test_make_files(self, monkeypatch):

        #def make_files(header_list, restore_abs_path, read_pipe,
        #    data_chunk, dry_run, decompress_obj, flushed)
        # TEST 1
        pytest.raises(Exception, rsync.make_files, [], '', False, '', True, object, True)

        #  TEST 2
        inode_bin_str = (
            b'{}\00{}\00{}\00{}\00{}'
            b'\00{}\00{}\00{}\00{}\00{}'
            b'\00{}\00{}\00{}\00{}\00{}').format(
                2, 0666, 0, 0, 112, 123456789,
                123456789, 'root', 'root',
                'b', '', 123456789, 2, 0, 0)
        header_list = '\00'.split(inode_bin_str)
        restore_abs_path = '/tmp'
        read_pipe = None
        data_chunk = b'aabbccddeeffrrggff'
        decompress_obj = None
        flushed = True
        dry_run = False

        pytest.raises(
            Exception, rsync.make_files, header_list, restore_abs_path, read_pipe,
            data_chunk, dry_run, decompress_obj, flushed)

        # TEST 3
        restore_abs_path = '/tmp'
        read_pipe = None
        data_chunk = b'aabbccddeeffrrggff'
        decompress_obj = None
        flushed = True
        dry_run = False
        inode_bin_str = (
            b'{}\00{}\00{}\00{}\00{}'
            b'\00{}\00{}\00{}\00{}\00{}'
            b'\00{}\00{}\00{}\00{}\00{}').format(
                2, 0666, 0, 0, 112, 123456789,
                123456789, 'root', 'root',
                'c', '', 123456789, 2, 0, 0)
        header_list = '\00'.split(inode_bin_str)
        pytest.raises(
            Exception, rsync.make_files, header_list,
            restore_abs_path, read_pipe,
            data_chunk, dry_run, decompress_obj, flushed)

        # TEST 4
        restore_abs_path = '/tmp/'
        read_pipe = None
        data_chunk = b'aabbccddeeffrrggff'
        decompress_obj = None
        flushed = True
        dry_run = False
        inode_bin_str = (
            b'{}\00{}\00{}\00{}\00{}'
            b'\00{}\00{}\00{}\00{}\00{}'
            b'\00{}\00{}\00{}\00{}\00{}').format(
                2, 0666, 0, 0, 112, 123456789,
                123456789, 'root', 'root',
                'l', '', 123456789, 2, 0, 0)
        header_list = '\00'.split(inode_bin_str)
        pytest.raises(
            Exception, rsync.make_files, header_list,
            restore_abs_path, read_pipe, data_chunk,
            dry_run, decompress_obj, flushed)

        # TEST 5
        restore_abs_path = '/tmp/'
        read_pipe = None
        data_chunk = b'aabbccddeeffrrggff'
        decompress_obj = None
        flushed = True
        dry_run = False
        inode_bin_str = (
            b'{}\00{}\00{}\00{}\00{}'
            b'\00{}\00{}\00{}\00{}\00{}'
            b'\00{}\00{}\00{}\00{}\00{}').format(
                2, 0666, 0, 0, 112, 123456789,
                123456789, 'root', 'root',
                's', '', 123456789, 2, 0, 0)
        header_list = '\00'.split(inode_bin_str)
        pytest.raises(
            Exception, rsync.make_files, header_list,
            restore_abs_path, read_pipe,
            data_chunk, dry_run, decompress_obj, flushed)

        # TEST 6
        fakeos = Os()
        import os
        monkeypatch.setattr(os, 'makedirs', fakeos.makedirs2)
        inode_bin_str = (
            b'{}\00{}\00{}\00{}\00{}'
            b'\00{}\00{}\00{}\00{}\00{}'
            b'\00{}\00{}\00{}\00{}\00{}').format(
                2, 0666, 0, 0, 112, 123456789,
                123456789, 'root', 'root',
                'd', '', 123456789, 2, 0, 0)
        header_list = '\00'.split(inode_bin_str)
        restore_abs_path = '/tmp/temp-file-freezer-test-make_files'
        open(restore_abs_path, 'wb').close()
        pytest.raises(
            Exception, rsync.make_files, header_list,
            restore_abs_path, read_pipe,
            data_chunk, dry_run, decompress_obj, flushed)

    def test_get_file_struct(self, monkeypatch):

        fs_path = '/tmp/does-not-exist'
        pytest.raises(Exception, rsync.get_file_struct, fs_path)

"""
    def test_rsync_get_previous_incremental(self, monkeypatch):
        return True
        #rsync_get_previous_incremental(
        #    backup_opt, remote_manifest_meta=None)

    def test_rsync_gen_delta(self, monkeypatch):
        return True
        #rsync_gen_delta(file_path_fd, file_meta, old_file_meta,
        #    buf_size=RSYNC_BLOCK_SIZE)

    def test_get_sign_delta(self, monkeypatch):
        return True
        # get_sign_delta(fs_path, new_meta_out, old_fs_meta=None)

"""
