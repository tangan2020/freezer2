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
from freezer.lib import pyrsync
import os
import logging
import json
from collections import OrderedDict
import pwd
import grp
import stat
import sys
import zlib


# Data block size of used by rsync to generate signature
RSYNC_BLOCK_SIZE = 4096
# Version of the meta data structure format
RSYNC_DATA_STRUCT_VERSION = 1
# Rsync main block size for streams, 32MB
RSYNC_BLOCK_BUFF_SIZE = 33554432


def gen_file_header(file_path, inode_str_struct):
    """Generate file header for rsync binary data file

    :param file_path: file path
    :return: file header structure
    """

    start_of_block = b'\00{0}\00'.format(file_path)
    header_size = len(start_of_block) + len(inode_str_struct)
    file_header = b'{0}{1}{2}'.format(
        header_size, start_of_block, inode_str_struct)

    return file_header


def make_file(fs_path, file_meta):
    """

    :param fs_path:
    :param file_meta:
    :return:
    """

    return True


def get_file_struct(fs_path):

    """Generate file meta data from file abs path.

    Return the meta data as OrderedDict structure and a binary string

    {'inode': {
        'mode': file_mode,
        'uid': os_stat.st_uid,
        'gid': os_stat.st_gid,
        'size': os_stat.st_size,
        'mtime': os_stat.st_mtime,
        'ctime': os_stat.st_ctime,
        'uname': pwd.getpwuid(os_stat.st_uid)[0],
        'gname': grp.getgrgid(os_stat.st_gid)[0],
        'ftype': file_type,
        'lname': lname}}

    :param fs_path: file abs path
    :return: file data structure
    """

    try:
        fs_path_fd = open(fs_path, 'rb')
        os_stat = os.fstat(fs_path_fd.fileno())
    except (IOError, OSError):
        os_stat = os.stat(fs_path)

    file_mode = os_stat.st_mode
    lname = ''
    if stat.S_ISREG(file_mode):
        file_type = 'r'
    elif stat.S_ISDIR(file_mode):
        file_type = 'd'
    elif stat.S_ISLNK(file_mode):
        file_type = 'l'
        lname = os.path.abspath(os.readlink(fs_path))
    elif stat.S_ISCHR(file_mode):
        file_type = 'c'
    elif stat.S_ISBLK(file_mode):
        file_type = 'b'
    elif stat.S_ISFIFO(file_mode):
        file_type = 'p'
    elif stat.S_ISSOCK(file_mode):
        file_type = 's'
    else:
        file_type = 'u'

    ctime = int(os_stat.st_ctime)
    mtime = int(os_stat.st_mtime)
    uname = pwd.getpwuid(os_stat.st_uid)[0]
    gname = grp.getgrgid(os_stat.st_gid)[0]

    inode_dict = OrderedDict(
        inode=OrderedDict(
            mode=file_mode,
            uid=os_stat.st_uid,
            gid=os_stat.st_gid,
            size=os_stat.st_size,
            mtime=mtime,
            ctime=ctime,
            uname=uname,
            gname=gname,
            ftype=file_type,
            lname=lname))

    inode_bin_str = (b'\00{0}\00{1}\00{2}\00{3}\00{4}'
                     b'\00{5}\00{6}\00{6}\00{7}\00{8}'
                     b'\00{9}\00{10}\00').format(
        RSYNC_DATA_STRUCT_VERSION, file_mode,
        os_stat.st_uid, os_stat.st_gid, os_stat.st_size,
        mtime, ctime, uname, gname, file_type, lname)

    return inode_dict, inode_bin_str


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
        'x-object-meta-meta-obj-name')

    # Write the tar meta data file in ~/.freezer. It will be
    # removed later on. If ~/.freezer does not exists it will be created'.
    utils.create_dir(backup_opt.workdir)

    previous_backup_meta_name_abs = False
    if previous_backup_meta_name:
        # If backup meta data file is available, download it and use it
        # as for tar incremental backup. Afte this, the
        # remote_manifest_meta['x-object-meta-meta-obj-name'] will be
        # update with the current tar meta data name and uploaded again
        previous_backup_meta_name_abs = "{0}/{1}".format(
            backup_opt.workdir, previous_backup_meta_name)
        try:
            swift.object_to_file(
                backup_opt, previous_backup_meta_name_abs)
        except Exception:
            logging.exception(
                ('[*] Backup metadata '
                 '{0} not available. Executing level 0 '
                 'backup '.format(previous_backup_meta_name)))

    return previous_backup_meta_name_abs


def rsync_gen_delta(
        file_path_fd, file_meta, old_file_meta, buf_size=RSYNC_BLOCK_SIZE):
    """

    :param file_path_fd:
    :param file_meta:
    :param old_file_meta:
    :param buf_size:
    :return:
    """

    if not old_file_meta:
        raise StopIteration

    old_file_mtime = old_file_meta['inode']['mtime']
    old_file_ctime = old_file_meta['inode']['ctime']
    fs_index_file_mtime = file_meta['inode']['mtime']
    fs_index_file_ctime = file_meta['inode']['ctime']

    file_change_flag = None
    if old_file_mtime != fs_index_file_mtime:
        file_change_flag = True
    elif old_file_ctime != fs_index_file_ctime:
        file_change_flag = True

    if file_change_flag:
        old_signature = old_file_meta['signature']
        for data_block in pyrsync.rsyncdelta(
                file_path_fd,
                (old_signature[0],
                 old_signature[1])).read(buf_size):
            yield data_block


def get_sign_delta(fs_path, new_meta_out, old_fs_meta=None):
    """

    :param fs_path:
    :param old_fs_meta:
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
            'backup_size_compressed': '',
            'platform': sys.platform},
        'path': fs_path,
        'broken_links': [],
        'rsync_struct_ver': RSYNC_DATA_STRUCT_VERSION}

    backup_size_on_disk = 0
    backup_size_compressed = 0
    compress_obj = zlib.compressobj(9)

    if os.path.isdir(fs_path):
        for root, dirs, files in os.walk(fs_path):

            inode_dict_struct, inode_str_struct = get_file_struct(root)
            files_meta['directories'][root] = inode_dict_struct
            backup_size_on_disk += os.path.getsize(root)
            file_header = gen_file_header(
                root, inode_str_struct)
            compressed_block = compress_obj.compress(file_header)
            backup_size_compressed += len(compressed_block)

            # Only for debug, please remove
            compressed_block = file_header
            yield compressed_block

            for name in files:
                file_path = os.path.join(root, name)
                inode_dict_struct, inode_str_struct = get_file_struct(
                    file_path)
                backup_size_on_disk += inode_dict_struct['inode']['size']
                file_header = gen_file_header(
                    file_path, inode_str_struct)
                # File size is header size + null bytes + file size
                file_size = len(file_header)

                try:
                    file_path_fd = open(file_path, 'rb')
                    files_meta['files'][file_path] = inode_dict_struct
                    files_meta['files'][file_path].update(
                        {'signature': pyrsync.blockchecksums(file_path_fd)})

                    # If old_fs_path is provided, it checks if old file mtime
                    # or ctime are different then the new ones
                    compressed_block = compress_obj.compress(file_header)
                    backup_size_compressed += len(compressed_block)

                    # Only for debug, please remove
                    compressed_block = file_header
                    yield compressed_block

                    # As pyrsync functions run thorough the file descriptor
                    # we need to set the set the pointer to the fd to 0.
                    file_path_fd.seek(0)

                    if old_fs_meta:
                        old_file_meta = old_fs_meta['files'].get(file_path)
                        if old_file_meta:
                            for data_block in rsync_gen_delta(
                                    file_path,
                                    files_meta[file_path],
                                    old_file_meta):
                                file_size += len(data_block)
                                compressed_block = compress_obj.compress(
                                    data_block)
                                backup_size_compressed += len(
                                    compressed_block)
                                # Only for debug, please remove
                                # compressed_block = data_block
                                yield compressed_block
                    else:
                        for data_block in file_path_fd.read(
                                RSYNC_BLOCK_BUFF_SIZE):
                            compressed_block = compress_obj.compress(
                                data_block)
                            file_size += len(data_block)
                            backup_size_compressed += len(
                                compressed_block)
                            # Only for debug, please remove
                            # compressed_block = data_block
                            yield compressed_block

                    files_meta['files'][file_path]['file_data_len'] = file_size
                    file_path_fd.close()
                except (IOError, OSError):
                    if os.path.islink(file_path):
                        files_meta['broken_links'].append(file_path)

    else:
        try:
            inode_dict_struct, inode_str_struct = get_file_struct(fs_path)
            backup_size_on_disk += inode_dict_struct['inode']['size']
            file_header = gen_file_header(
                fs_path, inode_str_struct)
            file_size = len(file_header)
            fs_path_fd = open(fs_path, 'rb')

            files_meta['files'][fs_path] = inode_dict_struct
            files_meta['files'][fs_path].update(
                {'signature': pyrsync.blockchecksums(fs_path_fd)})
            # If old_fs_path is provided, it checks if old file mtime or ctime
            # are different then the new ones
            compressed_block = compress_obj.compress(file_header)
            backup_size_compressed += len(compressed_block)
            # Only for debug, please remove
            compressed_block = file_header
            yield compressed_block

            if old_fs_meta:
                old_file_meta = old_fs_meta['files'].get(fs_path)
                if old_file_meta:
                    for data_block in rsync_gen_delta(
                            fs_path_fd,
                            files_meta[fs_path],
                            old_file_meta):
                        file_size += len(data_block)
                        compressed_block = compress_obj.compress(data_block)
                        backup_size_compressed += len(compressed_block)
                        # Only for debug, please remove
                        # compressed_block = data_block
                        yield compressed_block
            else:
                for data_block in fs_path_fd.read(
                        RSYNC_BLOCK_BUFF_SIZE):
                    file_size += len(data_block)
                    compressed_block = compress_obj.compress(data_block)
                    backup_size_compressed += len(compressed_block)
                    # Only for debug, please remove
                    # compressed_block = data_block
                    yield compressed_block

            files_meta['files'][fs_path]['file_data_len'] = file_size
            fs_path_fd.close()
        except (IOError, OSError):
            if os.path.islink(fs_path):
                files_meta['broken_links'].append(fs_path)

    # Flush any compressed buffered data
    flushed_data = compress_obj.flush()
    if flushed_data:
        backup_size_compressed += len(flushed_data)
        yield flushed_data

    files_meta['meta']['broken_links_tot'] = len(
        files_meta['broken_links'])
    files_meta['meta']['total_files'] = len(files_meta['files'])
    files_meta['meta']['total_directories'] = len(
        files_meta['directories'])
    files_meta['meta']['backup_size_on_disk'] = backup_size_on_disk
    files_meta['meta']['backup_size_compressed'] = backup_size_compressed
    files_meta['meta']['rsync_data_struct_ver'] = RSYNC_DATA_STRUCT_VERSION
    logging.info("[*] Backup session metrics: {0}".format(files_meta['meta']))

    json.dump(files_meta, open(new_meta_out, 'wb'))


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
