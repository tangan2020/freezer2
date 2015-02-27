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

        assert len(rsync.make_reg_file(
            size, file_path, backup_pipe_read, data_chunk,
            fakezlib, flushed)) > 0

        size = 10
        data_chunk = 'aa'
        file_path = '/tmp/freezer_test_make_reg_file-{}'.format(int(time.time()))
        flushed = False

        assert len(rsync.make_reg_file(
            size, file_path, backup_pipe_read, data_chunk,
            fakezlib, flushed)) > 0
        os.unlink(file_path)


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
        os.rmdir(file_path)

        open(file_path, 'w').close()
        os.symlink(file_path, link_to_file_path)
        file_mode = os.lstat(link_to_file_path)[stat.ST_MODE]
        file_type = rsync.get_file_type(file_mode, link_to_file_path)
        assert file_type[0] == 'l'
        assert type(file_type[1]) == str
        os.unlink(file_path)

        file_mode = 0600
        os.mknod(file_path, file_mode)
        file_type = rsync.get_file_type(file_mode, file_path)
        assert file_type[0] == 'u'
        os.unlink(file_path)

        file_mode = stat.S_IFBLK + 0600
        os.mknod(file_path, file_mode, 0)
        file_type = rsync.get_file_type(file_mode, file_path)
        assert file_type[0] == 'b'
        os.unlink(file_path)

        file_mode = stat.S_IFCHR + 0600
        os.mknod(file_path, file_mode, 0)
        file_type = rsync.get_file_type(file_mode, file_path)
        assert file_type[0] == 'c'
        os.unlink(file_path)

        file_mode = stat.S_IFIFO + 0600
        os.mkfifo(file_path, file_mode)
        file_type = rsync.get_file_type(file_mode, file_path)
        assert file_type[0] == 'p'
        os.unlink(file_path)

        file_mode = stat.S_IFSOCK + 0600
        open(file_path, 'w').close()
        file_type = rsync.get_file_type(file_mode, file_path)
        assert file_type[0] == 's'
        os.unlink(file_path)

    def test_rsync_restore(self, monkeypatch):

        fakelogging = FakeLogging()
        fakemultiprocessing = FakeMultiProcessing2()
        backup_pipe_read = backup_pipe_write = fakemultiprocessing.Pipe()
        fakezlib = FakeZlib()
        fakersync = FakeRsync()
        fakere3 = FakeRe3()
        fakere2 = FakeRe2()
        monkeypatch.setattr(logging, 'critical', fakelogging.critical)
        monkeypatch.setattr(logging, 'warning', fakelogging.warning)
        monkeypatch.setattr(logging, 'exception', fakelogging.exception)
        monkeypatch.setattr(logging, 'error', fakelogging.error)

        monkeypatch.setattr(zlib, 'decompressobj', fakezlib.decompressobj)
        restore_abs_path = '/tmp/freezer_test_rsync_backup-{}'.format(
            int(time.time()))
        monkeypatch.setattr(rsync, 'make_files', fakersync.fake_make_files)
        monkeypatch.setattr(re, 'search', fakere3.search)

        #os.makedirs(restore_abs_path)
        #assert rsync.rsync_restore(
        #    restore_abs_path, backup_pipe_read, dry_run=False) is None
        #os.rmdir(restore_abs_path)

        #fakemultiprocessing = FakeMultiProcessing()
        #os.makedirs(restore_abs_path)
        #monkeypatch.setattr(re, 'search', fakere2.search)
        #assert rsync.rsync_restore(
        #    restore_abs_path, backup_pipe_read, dry_run=False) is None
        #os.rmdir(restore_abs_path)

        #fakemultiprocessing = FakeMultiProcessing()
        #os.makedirs(restore_abs_path)
        #monkeypatch.setattr(re, 'search', fakere3.search)
        #assert rsync.rsync_restore(
        #    restore_abs_path, backup_pipe_read, dry_run=False) is None
        #os.rmdir(restore_abs_path)

"""
    def test_gen_file_header(self, monkeypatch):
        return True
        #gen_file_header(file_path, inode_str_struct)

    def test_make_files(self, monkeypatch):
        return True
        #make_filest(header_list, restore_abs_path, read_pipe,
        #data_chunk, dry_run, decompress_obj, flushed)

    def test_get_file_struct(self, monkeypatch):
        return True
        #get_file_struct(fs_path)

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

    def test_rsync_backup(self, monkeypatch):
        return True
        #    rsync_backup(backup_opt, backup_queue,
        #         remote_manifest_meta, new_rsync_meta_file_name)
"""