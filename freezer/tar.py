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
========================================================================

Freezer Tar related functions
"""

from freezer.utils import (
    validate_all_args, add_host_name_ts_level, create_dir, metadata,
    FileStream)
from freezer.swift import object_to_file
from freezer.winutils import (write_metadata, to_tuple)

try:
    from cStringIO import StringIO
except ImportError:
    from StringIO import StringIO

import re
import tarfile
import pwd
import grp
import shutil
import stat
import gzip
import multiprocessing
import os
import logging
import subprocess
import time
import sys



def tar_restore_args_valid(backup_opt_dict):
    required_list = [
        os.path.exists(backup_opt_dict.restore_abs_path)]
    try:
        valid_args = validate_all_args(required_list)   # might raise
        if not valid_args:
            raise Exception(('please provide ALL of the following '
                             'argument: --restore-abs-path'))
    except Exception as err:
        valid_args = False
        logging.critical('[*] Critical Error: {0}'.format(err))
    return valid_args


def tar_gunzip_to_stream(read_pipe, pipe_write_gunzip):
    """

    :param read_pipe:
    :param pipe_write_gunzip:
    :return:
    """

    string_io_tar = StringIO()
    fd_tar_gzip = gzip.GzipFile(mode='rb', fileobj=string_io_tar)
    while True:
        try:
            string_io_tar.write(read_pipe.recv_bytes())
        except EOFError:
            pipe_write_gunzip.send_bytes('')
            read_pipe.close()
            pipe_write_gunzip.close()

        pipe_write_gunzip.send_bytes(fd_tar_gzip.read())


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
    except Exception:
        current_uid = pwd.getpwnam(getpass.getuser()).pw_uid
        current_gid = grp.getgrnam(getpass.getuser()).gr_gid
        os.chown(name, current_uid, current_gid)
        os.utime(name, (mtime, mtime))
    except Exception as err:
        raise Exception(err)


def make_file(size, file_path, stream_pipe):
    """

    :param size:
    :param file_path:
    :param stream_pipe:
    :return:
    """
    n_of_blocks = (size // tarfile.BLOCKSIZE) + 1
    fd_curr_file = open(file_path, 'wb')

    for n in range(n_of_blocks):
        fd_curr_file.write(stream_pipe.recv_bytes())
    fd_curr_file.close()


def tar_from_stream_to_disk(pipe_read, restore_path):
    """

    :param pipe_read:
    :param restore_path:
    :return:
    """

    if os.path.isdir(restore_path):
        os.chdir(restore_path)
    else:
        raise Exception('[*] Error Restore path does not exist')

    null_block_count = 0
    while True:
        buff = pipe_read.recv_bytes()

        if not buff:
            break

        if re.search('^\0+$', buff):
            null_block_count += 1
            if null_block_count >= 2:
                break
            continue

        name = tarfile.nts(buff[0:100])
        mode = tarfile.nti(buff[100:108])
        uid = tarfile.nti(buff[108:116])
        gid = tarfile.nti(buff[116:124])
        size = tarfile.nti(buff[124:136])
        mtime = tarfile.nti(buff[136:148])
        typeflag = buff[156:157]
        linkname = tarfile.nts(buff[157:257])
        magic = tarfile.nts(buff[257:263])
        version = tarfile.nts(buff[263:265])
        uname = tarfile.nts(buff[265:297])
        gname = tarfile.nts(buff[297:329])
        prefix = tarfile.nts(buff[345:500])

        if re.search('\w', prefix):
            name = '{0}/{1}'.format(prefix, name)

        print ("\n\nname: {0}\nmode: {1}\nuid: {2}\ngid: {3}\nsize: {4}\n"
               "mtime: {5}\ntypeflag: {6}\nlinkname: {7}\n"
               "uname: {8}\ngname: {9}\nprefix: {10}\nmagic: {11}, version: {12}".format(
            name, mode, uid, gid, size, mtime,
            typeflag, linkname, uname, gname, prefix, magic, version))

        if os.path.isdir(name):
            shutil.rmtree(name)
        elif os.path.exists(name):
            os.unlink(name)

        if typeflag in tarfile.REGULAR_TYPES:
            size = tarfile.nti(buff[124:136])
            make_file(size, name, pipe_read)

        elif typeflag == tarfile.DIRTYPE:
            try:
                os.makedirs(name, mode)
            except Exception as error:
                raise Exception('[*] Error: {0}'.format(error))

        elif typeflag == tarfile.BLKTYPE:
            mode |= stat.S_IFBLK
            devmajor = tarfile.nti(buff[329:337])
            devminor = tarfile.nti(buff[337:345])
            try:
                new_dev = os.makedev(devmajor, devminor)
                os.mknod(name, mode, new_dev)
            except (OSError, IOError):
                pass

        elif typeflag == tarfile.CHRTYPE:
            mode |= stat.S_IFCHR
            devmajor = tarfile.nti(buff[329:337])
            devminor = tarfile.nti(buff[337:345])
            try:
                new_dev = os.makedev(devmajor, devminor)
                os.mknod(name, mode, new_dev)
            except (OSError, IOError):
                pass

        elif typeflag == tarfile.FIFOTYPE:
            os.mkfifo(name)

        elif typeflag == tarfile.LNKTYPE:
            link_name = tarfile.nts(buff[157:257])
            os.link(link_name, name)
        elif typeflag == tarfile.SYMTYPE:
            link_name = tarfile.nts(buff[157:257])
            os.symlink(link_name, name)
        else:
            size = tarfile.nti(buff[124:136])
            make_file(size, name, pipe_read)

        if typeflag is not tarfile.SYMTYPE:
            set_inode(uname, gname, mtime, name)


def tar_restore(backup_opt_dict, read_pipe):
    """Restore the provided file into backup_opt_dict.restore_abs_path
    Decrypt the file if backup_opt_dict.encrypt_pass_file key is provided

    :param backup_opt_dict:
    :param read_pipe:
    :return:
    """

    if not tar_restore_args_valid(backup_opt_dict):
        sys.exit(1)

    if sys.platform.startswith('linux'):
        if backup_opt_dict.dry_run:
            tar_cmd = ' {0} -z --incremental --list  \
                --ignore-zeros --warning=none'.format(
                backup_opt_dict.tar_path)
        else:
            tar_cmd = ' {0} -z --incremental --extract  \
                --unlink-first --ignore-zeros --warning=none --overwrite \
                --directory {1} '.format(
                backup_opt_dict.tar_path, backup_opt_dict.restore_abs_path)

        # Check if encryption file is provided and set the openssl decrypt
        # command accordingly
        if backup_opt_dict.encrypt_pass_file:
            openssl_cmd = " {0} enc -d -aes-256-cfb -pass file:{1}".format(
                backup_opt_dict.openssl_path,
                backup_opt_dict.encrypt_pass_file)
            tar_cmd = ' {0} | {1} '.format(openssl_cmd, tar_cmd)

        tar_cmd_proc = subprocess.Popen(
            tar_cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, shell=True,
            executable=backup_opt_dict.bash_path)

        # Start loop reading the pipe and pass the data to the tar std input.
        # If EOFError exception is raised, the loop end the std err will be
        # checked for errors.
        try:
            while True:
                tar_cmd_proc.stdin.write(read_pipe.recv_bytes())
        except EOFError:
            logging.info(
                '[*] Pipe closed as EOF reached. Data transmitted succesfully.')

        tar_err = tar_cmd_proc.communicate()[1]

        if 'error' in tar_err.lower():
            logging.exception('[*] Restore error: {0}'.format(tar_err))
            sys.exit(1)


def tar_incremental(
        tar_cmd, backup_opt_dict, curr_tar_meta, remote_manifest_meta=None):
    """
    Check if the backup already exist in swift. If the backup already
    exists, the related meta data and the tar incremental meta file will be
    downloaded. According to the meta data content, new options will be
    provided for the next meta data upload to swift and the existing tar meta
    file will be used in the current incremental backup. Also the level
    options will be checked and updated respectively
    """

    if not tar_cmd or not backup_opt_dict:
        logging.error(('[*] Error: tar_incremental, please provide tar_cmd '
                       'and backup options'))
        raise ValueError

    if not remote_manifest_meta:
        remote_manifest_meta = dict()
    # If returned object from check_backup is not a dict, the backup
    # is considered at first run, so a backup level 0 will be executed
    curr_backup_level = remote_manifest_meta.get(
        'x-object-meta-backup-current-level', '0')
    tar_meta = remote_manifest_meta.get(
        'x-object-meta-tar-meta-obj-name')
    tar_cmd_level = '--level={0} '.format(curr_backup_level)
    # Write the tar meta data file in ~/.freezer. It will be
    # removed later on. If ~/.freezer does not exists it will be created'.
    create_dir(backup_opt_dict.workdir)

    curr_tar_meta = '{0}/{1}'.format(
        backup_opt_dict.workdir, curr_tar_meta)
    tar_cmd_incr = ' --listed-incremental={0} '.format(curr_tar_meta)
    if tar_meta:
        # If tar meta data file is available, download it and use it
        # as for tar incremental backup. Afte this, the
        # remote_manifest_meta['x-object-meta-tar-meta-obj-name'] will be
        # update with the current tar meta data name and uploaded again
        tar_cmd_incr = ' --listed-incremental={0}/{1} '.format(
            backup_opt_dict.workdir, tar_meta)
        tar_meta_abs = "{0}/{1}".format(backup_opt_dict.workdir, tar_meta)
        try:
            object_to_file(
                backup_opt_dict, tar_meta_abs)
        except Exception:
            logging.warning(
                '[*] Tar metadata {0} not found. Executing level 0 backup\
                    '.format(tar_meta))

    tar_cmd = ' {0} {1} {2} '.format(tar_cmd, tar_cmd_level, tar_cmd_incr)
    return tar_cmd, backup_opt_dict, remote_manifest_meta


def gen_tar_command(
        opt_dict, meta_data_backup_file=False, time_stamp=int(time.time()),
        remote_manifest_meta=False):
    """
    Generate tar command options.
    """

    required_list = [
        opt_dict.backup_name,
        opt_dict.src_file,
        os.path.exists(opt_dict.src_file)]

    if not validate_all_args(required_list):
        raise Exception('Error: Please ALL the following options: '
                        '--path-to-backup, --backup-name')

    # Change che current working directory to op_dict.src_file
    os.chdir(os.path.normpath(opt_dict.src_file.strip()))

    logging.info('[*] Changing current working directory to: {0} \
    '.format(opt_dict.src_file))
    logging.info('[*] Backup started for: {0} \
    '.format(opt_dict.src_file))

    # Tar option for default behavior. Please refer to man tar to have
    # a better options explanation
    tar_command = ' {0} --create -z --warning=none \
        --no-check-device --one-file-system \
        --preserve-permissions --same-owner --seek \
        --ignore-failed-read '.format(opt_dict.tar_path)

    # Dereference hard and soft links according option choices.
    # 'soft' dereference soft links, 'hard' dereference hardlinks,
    # 'all' dereference both. Defaul 'none'.
    if opt_dict.dereference_symlink == 'soft':
        tar_command = ' {0} --dereference '.format(
            tar_command)
    if opt_dict.dereference_symlink == 'hard':
        tar_command = ' {0} --hard-dereference '.format(
            tar_command)
    if opt_dict.dereference_symlink == 'all':
        tar_command = ' {0} --hard-dereference --dereference '.format(
            tar_command)

    file_name = add_host_name_ts_level(opt_dict, time_stamp)
    meta_data_backup_file = u'tar_metadata_{0}'.format(file_name)
    # Incremental backup section
    if not opt_dict.no_incremental:
        (tar_command, opt_dict, remote_manifest_meta) = tar_incremental(
            tar_command, opt_dict, meta_data_backup_file,
            remote_manifest_meta)

    # End incremental backup section
    if opt_dict.exclude:
        tar_command = ' {0} --exclude="{1}" '.format(
            tar_command,
            opt_dict.exclude)

    tar_command = ' {0} . '.format(tar_command)
    # Encrypt data if passfile is provided
    if opt_dict.encrypt_pass_file:
        openssl_cmd = "{0} enc -aes-256-cfb -pass file:{1}".format(
            opt_dict.openssl_path, opt_dict.encrypt_pass_file)
        tar_command = '{0} | {1} '.format(tar_command, openssl_cmd)

    return opt_dict, tar_command, remote_manifest_meta


def tar_backup(opt_dict, tar_command, backup_queue):
    """
    Execute an incremental backup using tar options, specified as
    function arguments
    """

    # Set counters, index, limits and bufsize for subprocess
    buf_size = 1048576
    file_read_limit = 0
    file_chunk_index = 00000000
    tar_chunk = b''
    logging.info(
        '[*] Archiving and compressing files from {0}'.format(
            opt_dict.src_file))

    tar_process = subprocess.Popen(
        tar_command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        bufsize=buf_size, shell=True,
        executable=opt_dict.bash_path, env=os.environ.copy())

    # Iterate over tar process stdout
    for file_block in tar_process.stdout:
        tar_chunk += file_block
        file_read_limit += len(file_block)
        if file_read_limit >= opt_dict.max_seg_size:
            backup_queue.put(
                ({("%08d" % file_chunk_index): tar_chunk}))
            file_chunk_index += 1
            tar_chunk = b''
            file_read_limit = 0

    # Upload segments smaller then opt_dict.max_seg_size
    if len(tar_chunk) < opt_dict.max_seg_size:
        backup_queue.put(
            ({("%08d" % file_chunk_index): tar_chunk}))


def backup_stream(opt_dict, backup_queue):
    """Execute a no incremental backup using tarfile options, specified as
       function arguments
    """

    file_read_limit = 0
    file_chunk_index = 00000000
    tar_chunk = b''
    for file_block in tar_stream(opt_dict.src_file, opt_dict,
                                 exclude_files=opt_dict.exclude):
        tar_chunk += file_block
        file_read_limit += len(file_block)
        if file_read_limit >= opt_dict.max_seg_size:
            backup_queue.put(
                ({("%08d" % file_chunk_index): tar_chunk}))
            file_chunk_index += 1
            tar_chunk = b''
            file_read_limit = 0

    # Upload segments smaller then opt_dict.max_seg_size
    if len(tar_chunk) < opt_dict.max_seg_size:
        backup_queue.put(
            ({("%08d" % file_chunk_index): tar_chunk}))


def create_tar_stream(in_file, tar, opt_dict, buf_size=1048576):
    """Read a file and return a chunk of data embebed in a tarfile

    :param in_file: the file to process
    :param tar: tar object to write
    :param opt_dict: the main arguments dictionarie
    :param buf_size: the size of the block for reading the files
    """
    try:
        stat = os.stat(in_file)
        tar_info = tarfile.TarInfo(in_file)
        tar_info.uid = stat.st_uid
        tar_info.gid = stat.st_gid
        tar_info.size = stat.st_size
        tar_info.mtime = stat.st_mtime
        tar_info.mode = stat.st_mode
        tar_info.ctime = stat.st_ctime
        tar.addfile(tar_info)

        # TODO: don't store this on memory
        opt_dict.meta_data['files'][in_file] = {
            'uid': stat.st_uid,
            'gid': stat.st_gid,
            'size': stat.st_size,
            'mtime': stat.st_mtime,
            'ctime': stat.st_ctime,
            'mode': stat.st_mode
        }

        yield

        in_fp = open(in_file, 'rb')

        while True:
            s = in_fp.read(buf_size)

            if s:
                tar.fileobj.write(s)

                yield

            if len(s) < buf_size:
                blocks, remainder = divmod(tar_info.size,
                                           tarfile.BLOCKSIZE)

                if remainder > 0:
                    tar.fileobj.write(tarfile.NUL *
                                      (tarfile.BLOCKSIZE - remainder))

                    yield

                    blocks += 1

                tar.offset += blocks * tarfile.BLOCKSIZE
                break

        yield
        in_fp.close()

    except (OSError, IOError):
        opt_dict.meta_data['broken_links'].append(in_file)
        logging.error('[*] Error processing file {0}'.format(in_file))


def tar_stream(path_or_file, opt_dict, exclude_dirs=[], exclude_files=()):
    """Create a tarfile and stream the chunks over the network

    :param path_or_file: The path of the file or directory to backup
    :param opt_dict: the main argument dictionarie
    :param exclude_dirs: directories to exclude from the backup
    :param exclude_files: files to exclude from the backup
    """

    total_size = 0
    total_compressed_size = 0

    if opt_dict.encrypt_pass_file:
        raise Exception('[*] Encryption on windows not supported')

    # Change che current working directory to op_dict.src_file
    try:
        os.chdir(os.path.normpath(opt_dict.src_file.strip()))
    except Exception as error:
        raise Exception('[*] Failed to chdir to {0} with error {1}'.format(
            opt_dict.src_file, error))

    opt_dict.meta_data = metadata(opt_dict.absolute_path,
                                  opt_dict.src_file)

    if exclude_files:
        exclude_files = to_tuple(opt_dict.exclude)
    else:
        exclude_files = ()

    streaming = FileStream()
    tar = tarfile.TarFile.open(mode='w:', fileobj=streaming)

    # check if the path_or_file is a file
    if os.path.isfile(path_or_file):
        total_size = os.path.getsize(path_or_file)
        for i in create_tar_stream(path_or_file, tar, opt_dict):
            s = streaming.pop()
            if s:
                total_compressed_size += len(s)
                yield s
    else:
        # if the path_or_file is a path,
        # iterate on the top dir to exclude directories and files
        for root, dirs, files in os.walk('.', topdown=True):
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            files[:] = [f for f in files if not f.endswith(exclude_files)]
            for dir_ in dirs:
                opt_dict.meta_data['directories'].\
                    append(os.path.join(root, dir_))

            for file_ in files:
                file_ = os.path.join(root, file_)
                total_size += os.path.getsize(file_)
                for i in create_tar_stream(file_, tar, opt_dict):
                    s = streaming.pop()
                    if s:
                        total_compressed_size += len(s)
                        yield s
    tar.close()

    # process metadata
    opt_dict.meta_data['meta']['broken_links_tot'] = \
        len(opt_dict.meta_data['broken_links'])

    opt_dict.meta_data['meta']['total_files'] = \
        len(opt_dict.meta_data['files'])

    opt_dict.meta_data['meta']['total_directories'] = \
        len(opt_dict.meta_data['directories'])

    opt_dict.meta_data['meta']['backup_size_uncompressed'] = total_size

    opt_dict.meta_data['meta']['backup_size_compressed'] = \
        total_compressed_size

    logging.info("[*] Backup session metrics: {0}".format(opt_dict.meta_data))

    write_metadata(os.path.join(opt_dict.workdir, opt_dict.meta_data_file),
                   opt_dict.meta_data)
