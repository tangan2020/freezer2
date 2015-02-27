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
from freezer import swift
#validate_all_args, create_dir
from freezer.lib import pyrsync
import os
import logging
import json
from collections import OrderedDict

try:
    import cStringIO as StringIO
except ImportError:
    import StringIO


def rsync_get_previous_incremental(
        backup_opt, remote_manifest_meta=None):
    """

    :param backup_opt:
    :param remote_manifest_meta:
    :return:
    """

    if not remote_manifest_meta:
        remote_manifest_meta = dict()
    # If returned object from check_backup is not a dict, the backup
    # is considered at first run, so a backup level 0 will be executed
    previous_backup_meta_name = remote_manifest_meta.get(
        'x-object-meta-obj-name')

    # Write the tar meta data file in ~/.freezer. It will be
    # removed later on. If ~/.freezer does not exists it will be created'.
    utils.create_dir(backup_opt.workdir)

    previous_backup_meta_name_abs = False
    if previous_backup_meta_name:
        # If backup meta data file is available, download it and use it
        # as for tar incremental backup. Afte this, the
        # remote_manifest_meta['x-object-meta-obj-name'] will be
        # update with the current tar meta data name and uploaded again
        previous_backup_meta_name_abs = "{0}/{1}".format(
            backup_opt.workdir, previous_backup_meta_name)
        try:
            swift.object_to_file(
                backup_opt, previous_backup_meta_name_abs)
        except (OSError, IOError) as error:
            logging.exception(
                ('[*] Backup metadata '
                 '{0} not available. Executing level 0 backup: {1} '.format(
                     previous_backup_meta_name, error)))

    return previous_backup_meta_name_abs


def rsync_gen_delta(
        file_path_fd, file_meta, old_file_meta, buf_size=1048576):
    """Generate incremental deltas between files

    :param file_path_fd:
    :param file_meta:
    :param old_file_meta:
    :return:
    """

    if not old_file_meta:
        raise StopIteration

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
        try:
            for data_block in pyrsync.rsyncdelta(
                    file_path_fd,
                    (old_signature[0], old_signature[1])).read(buf_size):
                yield data_block
        except Exception:
            raise StopIteration


def get_sign_delta(fs_path, new_meta_out, previous_backup_meta_abs=None):
    """ Generate file signatures and eventually deltas

    :param fs_path:
    :param previous_backup_meta_abs:
    :param new_meta_out:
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
    buf_size = 1048576
    #gzip_obj = gzip.open(fileobj=abcd, 'wb')

    # Open previous backup meta and load it in memory as dictionary
    previous_backup_meta = None
    if previous_backup_meta_abs:
        try:
            previous_backup_meta = json.load(open(previous_backup_meta_abs, 'rb'))
        except (IOError, OSError) as error:
            raise Exception('[*] Error: gen_sign_delta: {0} '.format(error))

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
                    os_stat = os.fstat(file_path_fd.fileno())
                    files_meta['files'][file_path] = {
                        'inode': {
                            'st_mode': os_stat.st_mode,
                            'st_uid': os_stat.st_uid,
                            'st_gid': os_stat.st_gid,
                            'st_size': os_stat.st_size,
                            'st_mtime': os_stat.st_mtime,
                            'st_ctime': os_stat.st_ctime}}

                    files_meta['files'][file_path].update(
                        {'signature': pyrsync.blockchecksums(file_path_fd)})

                    # If old_fs_path is provided, it checks if old file mtime
                    # or ctime are different then the new ones
                    yield start_of_block

                    # As pyrsync functions run thorough the file descriptor
                    # we need to set the set the pointer to the fd to 0.
                    file_path_fd.seek(0)

                    if previous_backup_meta:
                        old_file_meta = previous_backup_meta['files'].get(file_path)
                        if old_file_meta:
                            for data_block in rsync_gen_delta(
                                    file_path,
                                    files_meta['files'][file_path],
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
            os_stat = os.fstat(fs_path_fd.fileno())

            start_of_block = b'\00\00{0}\00'.format(fs_path)
            end_of_block = b'\00\00'
            file_size = len(start_of_block) + len(end_of_block)

            files_meta['files'][fs_path] = {
                'inode': {
                    'st_mode': os_stat.st_mode,
                    'st_uid': os_stat.st_uid,
                    'st_gid': os_stat.st_gid,
                    'st_size': os_stat.st_size,
                    'st_mtime': os_stat.st_mtime,
                    'st_ctime': os_stat.st_ctime}}

            files_meta['files'][fs_path].update(
                {'signature': pyrsync.blockchecksums(fs_path_fd)})
            # If old_fs_path is provided, it checks if old file mtime or ctime
            # are different then the new ones
            yield start_of_block
            if previous_backup_meta:
                old_file_meta = previous_backup_meta['files'].get(fs_path)
                if old_file_meta:
                    for data_block in rsync_gen_delta(
                            fs_path_fd,
                            files_meta['files'][fs_path],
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
        files_meta['broken_links'])
    files_meta['meta']['total_files'] = len(files_meta['files'])
    files_meta['meta']['total_directories'] = len(
        files_meta['directories'])

    logging.info("[*] Backup session metrics: {0}".format(files_meta['meta']))

    json.dump(files_meta, open(new_meta_out, 'wb'))

    try:
        os.remove(previous_backup_meta_abs)
    except Exception:
        pass


def rsync_backup(backup_opt, backup_queue,
                 remote_manifest_meta, new_rsync_meta_file_name):
    """Execute backup using rsync

    If an existing rsync meta data is available the backup
    will be incremental, otherwise will be executed a level 0 backup

    :param backup_opt:
    :param backup_queue:
    :param remote_manifest_meta:
    :return:
    """

    fs_path = backup_opt.src_file
    max_seg_size = backup_opt.max_seg_size
    file_chunk_index = 0
    file_read_limit = 0
    data_chunk = b''
    logging.info(
        '[*] Recursively archiving and compressing files from {0}'.format(
            fs_path))

    # Generate rsync meta file abs path
    new_rsync_meta_file_name_abs = '{0}/{1}'.format(
        backup_opt.workdir, new_rsync_meta_file_name)

    # Retrieve previous backup meta, write it on disk and return the
    # abs path.
    old_rsync_meta_abs = rsync_get_previous_incremental(
        backup_opt, remote_manifest_meta)

    for file_block in get_sign_delta(
            fs_path, new_rsync_meta_file_name_abs, old_rsync_meta_abs):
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
