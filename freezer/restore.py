'''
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

Freezer restore modes related functions
'''

from freezer.tar import tar_restore
from freezer.swift import object_to_stream
from freezer.utils import (
    validate_all_args, get_match_backup, sort_backup_list)

import multiprocessing
import os
import logging
import re
import datetime
import time

#try:
#    from cStringIO import StringIO
#except ImportError:
from StringIO import StringIO
import tarfile
import pwd
import grp
import shutil
import stat
import getpass


def restore_fs(backup_opt_dict):
    '''
    Restore data from swift server to your local node. Data will be restored
    in the directory specified in backup_opt_dict.restore_abs_path. The
    object specified with the --get-object option will be downloaded from
    the Swift server and will be downloaded inside the parent directory of
    backup_opt_dict.restore_abs_path. If the object was compressed during
    backup time, then it is decrypted, decompressed and de-archived to
    backup_opt_dict.restore_abs_path. Before download the file, the size of
    the local volume/disk/partition will be computed. If there is enough space
    the full restore will be executed. Please remember to stop any service
    that require access to the data before to start the restore execution
    and to start the service at the end of the restore execution
    '''

    # List of mandatory values
    required_list = [
        os.path.exists(backup_opt_dict.restore_abs_path),
        backup_opt_dict.remote_obj_list,
        backup_opt_dict.container,
        backup_opt_dict.backup_name
    ]

    # Arguments validation. Raise ValueError is all the arguments are not True
    if not validate_all_args(required_list):
        raise ValueError('[*] Error: please provide ALL the following '
                         'arguments: a valid --restore-abs-path '
                         '--container --backup-name')

    if not backup_opt_dict.restore_from_date:
        logging.warning(('[*] Restore date time not available. Setting to '
                         'current datetime'))
        backup_opt_dict.restore_from_date = \
            re.sub(
                r'^(\S+?) (.+?:\d{,2})\.\d+?$', r'\1T\2',
                str(datetime.datetime.now()))

    # If restore_from_host is set to local hostname is not set in
    # backup_opt_dict.restore_from_host
    if backup_opt_dict.restore_from_host:
        backup_opt_dict.hostname = backup_opt_dict.restore_from_host

    # Check if there's a backup matching. If not raise Exception
    backup_opt_dict = get_match_backup(backup_opt_dict)
    if not backup_opt_dict.remote_match_backup:
        raise ValueError('No backup found matching for '
                         'backup name: {0}, hostname: {1}'
                         .format(backup_opt_dict.backup_name,
                                 backup_opt_dict.hostname))
    restore_fs_sort_obj(backup_opt_dict)


def restore_fs_sort_obj(backup_opt_dict):
    '''
    Take options dict as argument and sort/remove duplicate elements from
    backup_opt_dict.remote_match_backup and find the closes backup to the
    provided from backup_opt_dict.restore_from_date. Once the objects are
    looped backwards and the level 0 backup is found, along with the other
    level 1,2,n, is download the object from swift and untar them locally
    starting from level 0 to level N.
    '''

    # Convert backup_opt_dict.restore_from_date to timestamp
    fmt = '%Y-%m-%dT%H:%M:%S'
    opt_backup_date = datetime.datetime.strptime(
        backup_opt_dict.restore_from_date, fmt)
    opt_backup_timestamp = int(time.mktime(opt_backup_date.timetuple()))

    # Sort remote backup list using timestamp in reverse order,
    # that is from the newest to the oldest executed backup
    sorted_backups_list = sort_backup_list(backup_opt_dict)
    # Get the closest earlier backup to date set in
    # backup_opt_dict.restore_from_date
    closest_backup_list = []
    for backup_obj in sorted_backups_list:
        if backup_obj.startswith('tar_metadata'):
            continue
        obj_name_match = re.search(
            r'\S+?_{0}_(\d+)_(\d+?)$'.format(backup_opt_dict.backup_name),
            backup_obj, re.I)
        if not obj_name_match:
            continue
        # Ensure provided timestamp is bigger then object timestamp
        if opt_backup_timestamp >= int(obj_name_match.group(1)):
            closest_backup_list.append(backup_obj)
            # If level 0 is reached, break the loop as level 0 is the first
            # backup we want to restore
            if int(obj_name_match.group(2)) == 0:
                break

    if not closest_backup_list:
        raise ValueError('No matching backup name {0} found in '
                         'container {1} for hostname {2}'
                         .format(backup_opt_dict.backup_name,
                                 backup_opt_dict.container,
                                 backup_opt_dict.hostname))

    # Backups are looped from the last element of the list going
    # backwards, as we want to restore starting from the oldest object
    for backup in closest_backup_list[::-1]:
        write_pipe, read_pipe = multiprocessing.Pipe()
        process_stream = multiprocessing.Process(
            target=object_to_stream, args=(
                backup_opt_dict, write_pipe, read_pipe, backup,))
        process_stream.daemon = True
        process_stream.start()

        write_pipe.close()

        # If platofrm is Windows or Cygwin
        if True:

            # Instantiate pipes and start process to unzip data in stream
            pipe_write_guzip, pipe_read_guzip = multiprocessing.Pipe()
            tar_gunzip_stream_proc = multiprocessing.Process(
                target=tar_gunzip_to_stream, args=(read_pipe, pipe_write_guzip,))
            tar_gunzip_stream_proc.daemon = True
            tar_gunzip_stream_proc.start()

            # Instantiate pipes and start process read data from
            # pipe that contain unzipped data an write files to the disk
            pipe_write_guzip.close()
            read_pipe.close()
            pipe_write_untar, pipe_read_untar = multiprocessing.Pipe()
            tar_stream_proc = multiprocessing.Process(
                target=tar_from_stream_to_disk,
                args=(pipe_read_untar, backup_opt_dict.restore_abs_path,))
            tar_stream_proc.daemon = True
            tar_stream_proc.start()
            # Read unzipped data from pipe and put the data in the pipe
            # used by the process that will write files to the disk
            while True:
                try:
                    unzipped_data_chunk = pipe_read_guzip.recv_bytes()
                except EOFError:
                    break


                unzipped_data_stream = StringIO(unzipped_data_chunk)
                unzipped_data_stream_chunk = unzipped_data_stream.read(tarfile.BLOCKSIZE)
                pipe_write_untar.send_bytes(unzipped_data_stream_chunk)
                #    #unzipped_data_stream_chunk = unzipped_data_stream.read(tarfile.BLOCKSIZE)

            #pipe_write_untar.send_bytes('')
            pipe_write_untar.close()
            pipe_read_guzip.close()
            tar_gunzip_stream_proc.join()
            tar_stream_proc.join()


        else:
##########################
            # Start the tar pipe consumer process
            tar_stream = multiprocessing.Process(
                target=tar_restore, args=(backup_opt_dict, read_pipe))
            tar_stream.daemon = True
            tar_stream.start()
            read_pipe.close()
            process_stream.join()
            tar_stream.join()


            if tar_stream.exitcode:
                raise Exception('failed to restore file')

    logging.info(
        '[*] Restore execution successfully executed for backup name {0},\
            from container {1}, into directory {2}'.format(
            backup_opt_dict.backup_name, backup_opt_dict.container,
            backup_opt_dict.restore_abs_path))


def tar_gunzip_to_stream(pipe_read, pipe_write_gunzip):
    """

    :param read_pipe:
    :param pipe_write_gunzip:
    :return:
    """

    import zlib
    decompressor = zlib.decompressobj(zlib.MAX_WBITS|32)
#######################
    while True:
        data_chunk = b''
        try:
            while len(data_chunk) < tarfile.BLOCKSIZE:
                data_chunk += decompressor.decompress(pipe_read.recv_bytes())
            
        except EOFError:
            print "NO MORE DATA FROM TAR FILE"
            pipe_read.close()

        if not data_chunk:
            print "NOT MODE DATA CHUNK FROM TAR FILE"
            pipe_read.close()
            break

        print "LEN DATA CHUNK: {0}".format(len(data_chunk))
        data_chunk_decompressed_stream = StringIO(data_chunk)
        data_chunk_stream_block = data_chunk_decompressed_stream.read(tarfile.BLOCKSIZE)
        while data_chunk_stream_block:
            pipe_write_gunzip.send_bytes(data_chunk_stream_block)
            data_chunk_stream_block = data_chunk_decompressed_stream.read(tarfile.BLOCKSIZE)

        if decompressor.unused_data:
            print "LEN UNUSED DATA: {0}".format(len(decompressor.unused_data))
            unused_stream = StringIO(decompressor.unused_data)
            unused_stream_block = unused_stream.read(tarfile.BLOCKSIZE)

            while unused_stream_block:
                data_chunk_decompressed = decompressor.decompress(unused_stream_block)
                print "LEN UNUSED_STREAM BLOCK: {0}".format(len(data_chunk_decompressed))
                data_chunk_stream = StringIO(data_chunk_decompressed)
                data_chunk_block = data_chunk_stream.read(tarfile.BLOCKSIZE)

                while data_chunk_block:
                    pipe_write_gunzip.send_bytes(data_chunk_block)
                    data_chunk_block = data_chunk_stream.read(tarfile.BLOCKSIZE)

                unused_stream_block = unused_stream.read(tarfile.BLOCKSIZE)

    if decompressor.unused_data:
        print "UNUSED DATA STILL PRESENT: {0}".format(len(decompressor.unused_data))
        unused_fd = open('/tmp/unused_data', 'wb')
        unused_fd.write(decompressor.unused_data)

    reminder = decompressor.flush()
    if reminder:
        print "REMINDER: {0}".format(reminder)
        pipe_write_gunzip.send_bytes(reminder)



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
        try:
            current_uid = pwd.getpwnam(getpass.getuser()).pw_uid
            current_gid = grp.getgrnam(getpass.getuser()).gr_gid
            os.chown(name, current_uid, current_gid)
            os.utime(name, (mtime, mtime))
        except Exception as err:
            raise Exception(err)


def make_file(size, file_path, read_pipe):
    """

    :param size:
    :param file_path:
    :param stream_pipe:
    :return:
    """

    # File is created. If size is 0, no content is written and the
    # function return
    fd_curr_file = open(file_path, 'wb')
    if size == 0:
        fd_curr_file.close()
        return True

    n_of_blocks = (size // tarfile.BLOCKSIZE) + 1

    print "N OF TOTAL BLOCKS: {0}".format(n_of_blocks)
    for n in range(n_of_blocks):
        print "BLOCK ITERATION: {0}".format(n)
        #stream_block = b''
        #while len(stream_block) < tarfile.BLOCKSIZE:
        stream_block = read_pipe.recv_bytes()
        print 'LEN STREAM BLOCK STREAM CHUNK {0}'.format(len(stream_block))
        fd_curr_file.write(tarfile.nts(stream_block))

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
        try:
            buff = pipe_read.recv_bytes()
        except EOFError:
            pipe_read.close()
            print "BREAKING FROM tar_from_stream_to_disk"
            break

        #print "BUFF IN WHILE: {0}".format(buff)
        if re.search('^\0+$', buff):
            print "NULL FILLED BUFF"
            null_block_count += 1
            if null_block_count >= 2:
                pipe_read.close()
                break
            continue

        try:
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
        except Exception as error:
            print "BUF DECODE Exception: {0}\nBUFF: {1}".format(error, buff)
            #pipe_read.close()
            break

        if re.search('^\S', prefix):
            name = '{0}/{1}'.format(prefix, name)

        print ("\n\nname: {0}\nmode: {1}\nuid: {2}\ngid: {3}\nsize: {4}\n"
               "mtime: {5}\ntypeflag: {6}\nlinkname: {7}\n"
               "uname: {8}\ngname: {9}\nprefix: {10}\nmagic: {11}, version: {12}".format(
            name, mode, uid, gid, size, mtime,
            typeflag, linkname, uname, gname, prefix, magic, version))

        #if os.path.isdir(name):
        #    shutil.rmtree(name)
        if os.path.isfile(name):
            os.unlink(name)

        if typeflag in tarfile.REGULAR_TYPES:
            size = tarfile.nti(buff[124:136])
            make_file(size, name, pipe_read)

        elif typeflag == tarfile.DIRTYPE:
            #if name in ('./', '..', '.'):
            #    continue

            try:
                os.makedirs(name, mode)
            except Exception as error:
                pass
                #raise Exception('[*] Error: {0}'.format(error))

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

        print "SETTING INODE"
        if typeflag is not tarfile.SYMTYPE:
            set_inode(uname, gname, mtime, name)