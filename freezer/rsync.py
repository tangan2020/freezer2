"""Freezer rsync related functions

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

from freezer import utils
#validate_all_args, create_dir
from freezer import lib
import os
import logging
import json
from collections import OrderedDict

try:
    import cStringIO as StringIO
except ImportError:
    import StringIO


def rsync_gen_delta(file_path_fd, file_meta, old_file_meta, buf_size):
    """

    :param file_path_fd:
    :param file_meta:
    :param old_file_meta:
    :return:
    """

    if not old_file_meta:
        return False

    old_file_mtime = old_file_meta['inode']['st_mtime']
    old_file_ctime = old_file_meta['inode']['st_ctime']
    fs_index_file_mtime = file_meta['inode']['st_mtime']
    fs_index_file_ctime = file_meta['inode']['st_ctime']

    file_change_flag = None
    if old_file_mtime != fs_index_file_mtime:
        file_change_flag = True
    elif old_file_ctime != fs_index_file_ctime:
        file_change_flag = True

    if file_change_flag:
        old_signature = old_file_meta['signature']
        for data_block in lib.pyrsync.rsyncdelta(
                file_path_fd,
                (old_signature[0], old_signature[1])).read(buf_size):
            yield data_block


def get_sign_delta(fs_path, new_meta_out, old_fs_meta=None):
    """

    :param fs_path:
    :param old_fs_meta:
    :return:
    """

    files_meta = {
        'files': OrderedDict(),
        'directories': OrderedDict(),
        'meta': {
            'broken_links_tot': '',
            'total_files': '',
            'total_directories': '',
            'backup_size_on_disk': '',
            'backup_size_uncompressed': '',
            'backup_size_compressed': ''},
        'path': fs_path,
        'broken_links': []}

    directories_meta = {}
    buf_size = 16000000
    #gzip_obj = gzip.open(fileobj=abcd, 'wb')

    if os.path.isdir(fs_path):

        for root, dirs, files in os.walk(fs_path):
            os_stat = os.stat(root)
            directories_meta[root] = {
                'inode': {
                    'st_mode': os_stat.st_mode,
                    'st_uid': os_stat.st_uid,
                    'st_gid': os_stat.st_gid,
                    'st_size': os_stat.st_size,
                    'st_mtime': os_stat.st_mtime,
                    'st_ctime': os_stat.st_ctime}}

            for name in files:
                file_path = os.path.join(root, name)
                start_of_block = b'\00\00{0}\00'.format(file_path)
                end_of_block = b'\00\00'

                file_size = len(start_of_block) + len(end_of_block)

                try:
                    file_path_fd = open(file_path, 'rb')
                    os_stat = os.fstat(file_path_fd)
                    files_meta['files'][file_path] = {
                        'inode': {
                            'st_mode': os_stat.st_mode,
                            'st_uid': os_stat.st_uid,
                            'st_gid': os_stat.st_gid,
                            'st_size': os_stat.st_size,
                            'st_mtime': os_stat.st_mtime,
                            'st_ctime': os_stat.st_ctime}}

                    files_meta[file_path].update(
                        {'signature': lib.pyrsync.blockchecksums(file_path_fd)})

                    # If old_fs_path is provided, it checks if old file mtime
                    # or ctime are different then the new ones
                    yield start_of_block
                    if old_fs_meta:
                        old_file_meta = old_fs_meta['files'].get(file_path)
                        if old_file_meta:
                            for data_block in rsync_gen_delta(
                                    file_path,
                                    files_meta[file_path],
                                    old_file_meta):
                                file_size += len(data_block)
                                yield data_block
                    else:
                        for data_block in file_path_fd.read(buf_size):
                            file_size += len(data_block)
                            yield data_block

                    yield end_of_block
                    files_meta['files'][file_path]['block_len'] = file_size
                    file_path_fd.close()
                except (IOError, OSError):
                    if os.path.islink(file_path):
                        files_meta['broken_links'].append(file_path)

    else:
        try:
            fs_path_fd = open(fs_path, 'rb')
            os_stat = os.fstat(fs_path_fd)

            start_of_block = b'\00\00{0}\00'.format(fs_path)
            end_of_block = b'\00\00'
            file_size = len(start_of_block) + len(end_of_block)

            files_meta[fs_path] = {
                'inode': {
                    'st_mode': os_stat.st_mode,
                    'st_uid': os_stat.st_uid,
                    'st_gid': os_stat.st_gid,
                    'st_size': os_stat.st_size,
                    'st_mtime': os_stat.st_mtime,
                    'st_ctime': os_stat.st_ctime}}

            files_meta[fs_path].update(
                {'signature': lib.pyrsync.blockchecksums(fs_path_fd)})
            # If old_fs_path is provided, it checks if old file mtime or ctime
            # are different then the new ones
            yield start_of_block
            if old_fs_meta:
                old_file_meta = old_fs_meta['files'].get(fs_path)
                if old_file_meta:
                    for data_block in rsync_gen_delta(
                            fs_path_fd,
                            files_meta[fs_path],
                            old_file_meta):
                        file_size += len(data_block)
                        yield data_block
            else:
                for data_block in fs_path_fd.read(buf_size):
                    file_size += len(data_block)
                    yield data_block

            yield end_of_block

            files_meta['files'][fs_path_fd]['block_len'] = file_size
            fs_path_fd.close()
        except (IOError, OSError):
            if os.path.islink(fs_path):
                files_meta['broken_links'].append(fs_path)

    files_meta['meta']['broken_links_tot'] = len(
        files_meta['files']['broken_links'])
    files_meta['meta']['total_files'] = len(files_meta['files'])
    files_meta['meta']['total_directories'] = len(
        files_meta['directories'])

    logging.info("[*] Backup session metrics: {0}".format(files_meta['meta']))

    json.dump(files_meta, open(new_meta_out, 'wb'))


def rsync_backup(
        fs_path, max_seg_size, backup_queue, old_rsync_meta, new_rsync_meta):
    """Execute backup using rsync

    If an existing rsync meta data is available the backup
    will be incremental, otherwise will be executed a level 0 backup

    :param fs_path:
    :param max_seg_size:
    :param backup_queue:
    :param old_rsync_meta:
    :param new_rsync_meta:
    :return:
    """

    file_chunk_index = 0
    file_read_limit = 0
    data_chunk = b''
    logging.info(
        '[*] Recursively archiving and compressing files from {0}'.format(
            fs_path))

    for file_block in get_sign_delta(
            fs_path, new_rsync_meta, old_rsync_meta):
        data_chunk += file_block
        file_read_limit += len(file_block)

        if file_read_limit >= max_seg_size:
            backup_queue.put(
                ({("%08d" % file_chunk_index): data_chunk}))
            file_chunk_index += 1
            data_chunk = b''
            file_read_limit = 0

    # Upload segments smaller then opt_dict.max_seg_size
    if len(data_chunk) < max_seg_size:
        backup_queue.put(
            ({("%08d" % file_chunk_index): data_chunk}))
