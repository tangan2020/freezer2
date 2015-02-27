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
import pwd
import grp
import stat
import sys
import zlib
import re
import getpass

try:
    from cStringIO import StringIO
except ImportError:
    from StringIO import StringIO


# Data block size of used by rsync to generate signature
RSYNC_BLOCK_SIZE = 4096
# Version of the meta data structure format
RSYNC_DATA_STRUCT_VERSION = 1
# Rsync main block size for streams, 32MB
RSYNC_BLOCK_BUFF_SIZE = 33554432
# Files type where file data content can be backed up or restored
REG_FILE = ('r', 'u')


def make_reg_file(size, file_path, read_pipe, data_chunk, decompress_obj):
    """

    :param size:
    :param file_path:
    :param file_data:
    :return:
    """

    # File is created. If size is 0, no content is written and the
    # function return
    fd_curr_file = open(file_path, 'wb')

    while size:
        written_data = min(len(data_chunk), size)
        fd_curr_file.write(data_chunk[:written_data])
        data_chunk = data_chunk[written_data:]
        size -= written_data
        if size > 0:
            try:
                #data_chunk += decompress_obj.decompress(read_pipe.recv_bytes())
                data_chunk = read_pipe.recv_bytes()
            except EOFError:
                print "EOFError in make_reg_file: {0}".format(len(data_chunk))
                #data_chunk = data_chunk_reminder + decompress_obj.flush()
                break

    fd_curr_file.close()
    return data_chunk


def set_inode(uname, gname, mtime, name):
    """

    :param uname:
    :param gname:
    :param mtime:
    :param name:
    :return:
    """

    try:
        current_uid = pwd.getpwnam(uname).pw_uid
        current_gid = grp.getgrnam(gname).gr_gid
        os.chown(name, current_uid, current_gid)
        os.utime(name, (mtime, mtime))
    except (IOError, OSError):
        try:
            current_uid = pwd.getpwnam(getpass.getuser()).pw_uid
            current_gid = grp.getgrnam(getpass.getuser()).gr_gid
            os.chown(name, current_uid, current_gid)
            os.utime(name, (mtime, mtime))
        except (OSError, IOError) as err:
            raise Exception(err)


def get_block_from_pipe(read_pipe, buff, block_len):
    """

    :param read_pipe:
    :param buff:
    :param block_len:
    :return:
    """

    while len(buff) < block_len:
        try:
            buff += read_pipe.recv_bytes()
        except EOFError:
            raise EOFError

    data_chunk = buff[:block_len]
    buff = buff[block_len:]
    return data_chunk, buff


def get_file_type(file_mode, fs_path):
    """Extract file type from the the file mode retrieved
    from file abs path

    :param file_mode:
    :param fs_path:
    :return:
    """

    if stat.S_ISREG(file_mode):
        return 'r', ''
    if stat.S_ISDIR(file_mode):
        return 'd', ''
    if stat.S_ISLNK(file_mode):
        return 'l',  os.readlink(fs_path)
    if stat.S_ISCHR(file_mode):
        return 'c', ''
    if stat.S_ISBLK(file_mode):
        return 'b', ''
    if stat.S_ISFIFO(file_mode):
        return 'p', ''
    if stat.S_ISSOCK(file_mode):
        return 's', ''

    return 'u', ''


def rsync_restore(restore_abs_path, read_pipe, dry_run=False):
    """Restore the provided file into restore_abs_path.

    Decrypt the file if backup_opt_dict.encrypt_pass_file key is provided.
    Freezer rsync header data structure:

        header_len, RSYNC_DATA_STRUCT_VERSION, file_mode,
        os_stat.st_uid, os_stat.st_gid, os_stat.st_size,
        mtime, ctime, uname, gname, file_type, linkname

    :return:
    """

    if not os.path.exists(restore_abs_path):
        raise ValueError(
            '[*] Error: provided restore path does not exist: {0}'.format(
                restore_abs_path))

    # How do we do dry run for rsync backup type?
    # restore_abs_path == /dev/null?? Can be ok
    if dry_run:
        return True

    # Start loop reading the pipe and pass the data to the tar std input.
    # If EOFError exception is raised, the loop end the std err will be
    # checked for errors.
    decompress_obj = zlib.decompressobj(zlib.MAX_WBITS|32)
    #data_chunk = decompress_obj.decompress(read_pipe.recv_bytes())
    # ['94', 'freezer/tar.py', '1', '33188', '1000', '1000', '8459', '1406065450', '1406065461', 'anakin', 'anakin', 'r', '', '2129947', '1', '35', '0']
    #header_str = (r'^(\d{1,})\00.{1,}\00\d{1,}\00\d{1,}\00\d{1,}\00\d{1,}\00\d{1,}\00\d{1,}\00'
    #              '\d{1,}\00\w{1,}\00\w{1,}\00\w{1,}\00.{1,}\00\d{1,}\00\d{1,}\00\d{1,}\00\d{1,}')
    #header_re = re.compile(r'^(\d+?)\00.+?\00\d+?\00\d+?\00\d+?\00\d+?\00\d+?\00\d+?\00\d+?\00\w+?\00\w+?\00\w\00.+?\00\d+?\00\d+?\00\d+?\00\d+?')
    data_chunk = read_pipe.recv_bytes()
    header_str = r'^(\d{1,})\00'
    flushed = False
    while True:
        header_match = re.search(header_str, data_chunk)
        if not header_match and not flushed:
            try:
                data_chunk += read_pipe.recv_bytes()
                #data_chunk += decompress_obj.decompress(read_pipe.recv_bytes())
                print "LEN DATA_CHUNK INSIDE RECV: {0}".format(len(data_chunk))
                continue
            except EOFError:
                print "LEG DATA CHUNK AFTER EOFError: {0}".format(len(data_chunk))
                print "EOFERROR data chunk: {0}".format(data_chunk[:100])
                data_chunk = data_chunk.lstrip()
                #data_chunk += decompress_obj.flush()
                flushed = True
                continue

        print "LEN DATA CHUNK: {0}".format(len(data_chunk))
        if flushed and not data_chunk:
            break

        header_len = int(header_match.group(1))
        if header_len > len(data_chunk):
            print "HEADER LEN BIGGER THEN DATA CHUNK!!!!!"
        header = data_chunk[:header_len]
        header_list = header.split('\00')
        data_chunk = data_chunk[header_len:]
        print "HEADER LEN: {0}".format(header_len)
        print "HEADER LIST: {0}".format(header_list)
        print "HEADER LEN FROM HEADER: {0}".format(len(header))

        data_chunk = make_files(
            header_list, restore_abs_path, read_pipe, data_chunk,
            dry_run, decompress_obj)

        print "DATA_CHUNK AFTER MAKE FILES: {0}".format(data_chunk[:120])

def gen_file_header(file_path, inode_str_struct):
    """Generate file header for rsync binary data file

    :param file_path: file path
    :return: file header structure
    """

    start_of_block = b'\00{0}\00'.format(file_path)
    header_size = len(start_of_block) + len(inode_str_struct)
    header_size += len(str(header_size))
    file_header = b'{0}{1}{2}'.format(
        header_size, start_of_block, inode_str_struct)

    return file_header


def make_files(
        header_list, restore_abs_path, read_pipe,
        data_chunk, dry_run, decompress_obj):
    """

    Header list binary structure:

    header_len, file_abs_path, RSYNC_DATA_STRUCT_VERSION, file_mode,
    os_stat.st_uid, os_stat.st_gid, os_stat.st_size,
    mtime, ctime, uname, gname, file_type, linkname

    :param header_list:
    :param file_data_chunk:
    :return:
    """

    (header_len, file_path, data_ver, file_mode, uid, gid, size,
    mtime, ctime, uname, gname, file_type, link_name, inumber, nlink,
    devminor, devmajor) = header_list

    print ("\n\n\nheader_len: {0}\nfile_abs_path: {1}\ndata_ver: {2}\nfile_mode: {3}\nuid: {4}\n"
           "gid: {5}\nsize: {6}\nmtime: {7}\n"
           "ctime: {8}\nuname: {9}\ngname: {10}\nfile_type: {11}\n"
           "link_name: {12}\ninumber: {13}\nnlink: {14}\ndevminor: {15}\ndevmajor: {16}".format(
            header_len, file_path, data_ver, file_mode, uid, gid, size,
            mtime, ctime, uname, gname,
            file_type, link_name, inumber, nlink, devminor, devmajor))

    # Data format conversion
    file_mode = int(file_mode)
    size = int(size)
    mtime = int(mtime)
    file_abs_path = '{0}/{1}'.format(restore_abs_path, file_path)

    if not os.path.isdir(file_abs_path) and os.path.exists(file_abs_path):
        os.unlink(file_abs_path)

    if file_type in REG_FILE:
        data_chunk = make_reg_file(size, file_abs_path, read_pipe, data_chunk, decompress_obj)

    elif file_type == 'd':
        try:
            os.makedirs(file_abs_path, file_mode)
        except (OSError, IOError) as error:
            logging.warning(
                '[*] Directory {0} creation error: {1}'.format(
                    file_abs_path, error))

    elif file_type == 'b':
        file_mode |= stat.S_IFBLK
        try:
            devmajor = int(devmajor)
            devminor = int(devminor)
            new_dev = os.makedev(devmajor, devminor)
            os.mknod(file_abs_path, file_mode, new_dev)
        except (OSError, IOError) as error:
            logging.warning(
                '[*] Block file {0} creation error: {1}'.format(
                    file_abs_path, error))

    elif file_type == 'c':
        file_mode |= stat.S_IFCHR
        try:
            devmajor = int(devmajor)
            devminor = int(devminor)
            new_dev = os.makedev(devmajor, devminor)
            os.mknod(file_abs_path, file_mode, new_dev)
        except (OSError, IOError) as error:
            logging.warning(
                '[*] Character file {0} creation error: {1}'.format(
                    file_abs_path, error))

    elif file_type == 'p':
        try:
            os.mkfifo(file_abs_path)
        except (OSError, IOError) as error:
            logging.warning(
                '[*] FIFO or Pipe file {0} creation error: {1}'.format(
                    file_abs_path, error))

    # We need to add support for hard links.
    # Currently hardlinks are threaded as the file they points to.
    #elif file_type == 'l':
    #    os.link(link_name, file_abs_path)

    elif file_type == 'l':
        try:
            os.symlink(link_name, file_abs_path)
        except (OSError, IOError) as error:
            logging.warning(
                '[*] Link file {0} creation error: {1}'.format(
                    file_abs_path, error))

    if file_type != 'l':
        set_inode(uname, gname, mtime, file_abs_path)

    return data_chunk


def get_file_struct(fs_path):

    """Generate file meta data from file abs path.

    Return the meta data as a dict structure and a binary string

        {'inode': {
            'inumber': os_stat.st_ino,
            'nlink': os_stat.st_nlink,
            'mode': file_mode,
            'uid': os_stat.st_uid,
            'gid': os_stat.st_gid,
            'size': os_stat.st_size,
            'devmajor': os.major(dev),
            'devminor': os.minor(dev),
            'mtime': mtime,
            'ctime': ctime,
            'uname': uname,
            'gname': gname,
            'ftype': file_type,
            'lname': lname
            }
        }

    :param fs_path: file abs path
    :return: file data structure
    """

    try:
        os_stat = os.lstat(fs_path)
    except (OSError, IOError):
        os_stat = os.stat(fs_path)

    file_mode = os_stat.st_mode
    file_type, lname = get_file_type(file_mode, fs_path)

    # If file_type is a socket return False
    if file_type == 's':
        return False, False

    ctime = int(os_stat.st_ctime)
    mtime = int(os_stat.st_mtime)
    uname = pwd.getpwuid(os_stat.st_uid)[0]
    gname = grp.getgrgid(os_stat.st_gid)[0]

    dev = os_stat.st_dev
    inumber = os_stat.st_ino
    nlink = os_stat.st_nlink
    uid = os_stat.st_uid
    gid = os_stat.st_gid
    size = os_stat.st_size
    devmajor = os.major(dev)
    devminor = os.minor(dev)

    inode_dict = {
        'inode': {
            'inumber': inumber,
            'nlink': nlink,
            'mode': file_mode,
            'uid': uid,
            'gid': gid,
            'size': size,
            'devmajor': devmajor,
            'devminor': devminor,
            'mtime': mtime,
            'ctime': ctime,
            'uname': uname,
            'gname': gname,
            'ftype': file_type,
            'lname': lname}}

    inode_bin_str = (b'{}\00{}\00{}\00{}\00{}'
                     b'\00{}\00{}\00{}\00{}\00{}'
                     b'\00{}\00{}\00{}\00{}\00{}').format(
        RSYNC_DATA_STRUCT_VERSION, file_mode, uid, gid, size, mtime, ctime,
        uname, gname, file_type, lname, inumber, nlink, devminor, devmajor)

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
        file_path_fd, file_meta, old_file_meta,
        buf_size=RSYNC_BLOCK_SIZE):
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
        'files': {},
        'directories': {},
        'meta': {
            'broken_links_tot': '',
            'total_files': '',
            'total_directories': '',
            'backup_size_on_disk': '',
            'backup_size_uncompressed': '',
            'backup_size_compressed': '',
            'platform': sys.platform},
        'abs_backup_path': fs_path,
        'broken_links': [],
        'rsync_struct_ver': RSYNC_DATA_STRUCT_VERSION}

    backup_size_on_disk = 0
    backup_size_compressed = 0
    compress_obj = zlib.compressobj(9)

    if os.path.isdir(fs_path):
        # If given path is a directory, change cwd to path to backup
        os.chdir(fs_path)
        for root, dirs, files in os.walk(fs_path):
            rel_path = os.path.relpath(root, fs_path)

            inode_dict_struct, inode_str_struct = get_file_struct(rel_path)
            if inode_dict_struct is False:
                continue

            files_meta['directories'][root] = inode_dict_struct
            backup_size_on_disk += os.path.getsize(rel_path)
            file_header = gen_file_header(
                rel_path, inode_str_struct)
            compressed_block = compress_obj.compress(file_header)
            backup_size_compressed += len(compressed_block)

            # Only for debug, please remove
            compressed_block = file_header
            yield compressed_block

            for name in files:
                file_path = os.path.join(root, name)
                rel_path = os.path.relpath(file_path, fs_path)
                inode_dict_struct, inode_str_struct = get_file_struct(
                    rel_path)
                if inode_dict_struct is False:
                    continue
                backup_size_on_disk += inode_dict_struct['inode']['size']
                file_header = gen_file_header(
                    rel_path, inode_str_struct)
                # File size is header size + null bytes + file size
                file_size = len(file_header)
                try:
                    files_meta['files'][rel_path] = inode_dict_struct
                    # Files type where the file content can be backed up

                    if inode_dict_struct['inode']['ftype'] in REG_FILE:
                        file_path_fd = open(rel_path, 'rb')
                        files_meta['files'][rel_path].update(
                            {'signature': pyrsync.blockchecksums(
                                file_path_fd)})
                    else:
                        files_meta['files'][rel_path].update(
                            {'signature': [[], []]})
                    # If old_fs_path is provided, it checks if old file mtime
                    # or ctime are different then the new ones
                    compressed_block = compress_obj.compress(file_header)
                    backup_size_compressed += len(compressed_block)

                    # Only for debug, please remove
                    compressed_block = file_header
                    yield compressed_block

                    # As pyrsync functions run thorough the file descriptor
                    # we need to set the set the pointer to the fd to 0.

                    if old_fs_meta:
                        old_file_meta = old_fs_meta['files'].get(rel_path)
                        if old_file_meta:
                            if inode_dict_struct['inode']['ftype'] in REG_FILE:
                                file_path_fd.seek(0)
                                for data_block in rsync_gen_delta(
                                        rel_path,
                                        files_meta[rel_path],
                                        old_file_meta):
                                    file_size += len(data_block)
                                    compressed_block = compress_obj.compress(
                                        data_block)
                                    backup_size_compressed += len(
                                        compressed_block)
                                    # Only for debug, please remove
                                    compressed_block = data_block
                                    yield compressed_block
                    else:
                        # Backup file data content only if the file type is
                        # regular or unknown
                        if inode_dict_struct['inode']['ftype'] in REG_FILE:
                            file_path_fd.seek(0)
                            for data_block in file_path_fd.read(
                                    RSYNC_BLOCK_BUFF_SIZE):
                                compressed_block = compress_obj.compress(
                                    data_block)
                                file_size += len(data_block)
                                backup_size_compressed += len(
                                    compressed_block)
                                # Only for debug, please remove
                                compressed_block = data_block
                                yield compressed_block

                    files_meta['files'][rel_path]['file_data_len'] = file_size
                    if inode_dict_struct['inode']['ftype'] in REG_FILE:
                        file_path_fd.close()
                except (IOError, OSError):
                    if os.path.islink(file_path):
                        files_meta['broken_links'].append(rel_path)

    else:
        try:
            inode_dict_struct, inode_str_struct = get_file_struct(fs_path)
            if inode_dict_struct is False:
                raise IOError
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
            #compressed_block = file_header
            yield compressed_block

            if old_fs_meta:
                old_file_meta = old_fs_meta['files'].get(fs_path)
                if old_file_meta:
                    if inode_dict_struct['inode']['ftype'] in REG_FILE:
                        for data_block in rsync_gen_delta(
                                fs_path_fd,
                                files_meta[fs_path],
                                old_file_meta):
                            file_size += len(data_block)
                            compressed_block = compress_obj.compress(
                                data_block)
                            backup_size_compressed += len(compressed_block)
                            # Only for debug, please remove
                            compressed_block = data_block
                            yield compressed_block
            else:
                if inode_dict_struct['inode']['ftype'] in REG_FILE:
                    for data_block in fs_path_fd.read(
                            RSYNC_BLOCK_BUFF_SIZE):
                        file_size += len(data_block)
                        compressed_block = compress_obj.compress(data_block)
                        backup_size_compressed += len(compressed_block)
                        # Only for debug, please remove
                        compressed_block = data_block
                        yield compressed_block

            files_meta['files'][fs_path]['file_data_len'] = file_size
            if inode_dict_struct['inode']['ftype'] in REG_FILE:
                fs_path_fd.close()
        except (IOError, OSError):
            if os.path.islink(fs_path):
                files_meta['broken_links'].append(fs_path)

    # Flush any compressed buffered data
    #flushed_data = compress_obj.flush()
    #if flushed_data:
    #    backup_size_compressed += len(flushed_data)
    #    yield flushed_data

    # General metrics to be uploaded
    files_meta['meta']['broken_links_tot'] = len(
        files_meta['broken_links'])
    files_meta['meta']['total_files'] = len(files_meta['files'])
    files_meta['meta']['total_directories'] = len(
        files_meta['directories'])
    files_meta['meta']['backup_size_on_disk'] = backup_size_on_disk
    files_meta['meta']['backup_size_compressed'] = backup_size_compressed
    files_meta['meta']['rsync_data_struct_ver'] = RSYNC_DATA_STRUCT_VERSION
    logging.info("[*] Backup session metrics: {0}".format(
        files_meta['meta']))

    # Is this needed?
    json.dump(files_meta, open(new_meta_out, 'wb'))


def rsync_backup(backup_opt, backup_queue,
                 remote_manifest_meta, new_rsync_meta_file_name):
    """Execute backup using rsync

    If an existing rsync meta data is available the backup
    will be incremental, otherwise will be executed a level 0 backup

    :param backup_opt:
    :param backup_queue:
    :param remote_manifest_meta:
    :param new_rsync_meta_file_name:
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
    new_rsync_meta_file_name_abs = '/{0}/{1}'.format(
        backup_opt.workdir, new_rsync_meta_file_name)

    # Retrieve previous backup meta, write it on disk and return the
    # abs path.
    old_rsync_meta_abs = rsync_get_previous_incremental(
        backup_opt, remote_manifest_meta)

    # Incremental backup still not supported for rsync backup type:
    old_rsync_meta_abs = None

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
