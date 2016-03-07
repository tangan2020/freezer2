"""Freezer rsync incremental engine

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

from freezer.engine.engine import BackupEngine
from freezer.engine.rsync import pyrsync

import getpass
import grp
import logging
import os
from oslo_log import log
import json
import pwd
import re
import stat
from six.moves import cStringIO
import sys
import zlib


LOG = log.getLogger(__name__)

# Data block size of used by rsync to generate signature
RSYNC_BLOCK_SIZE = 1048576
# Version of the meta data structure format
RSYNC_DATA_STRUCT_VERSION = 1
# Rsync main block size for streams, 32MB (1024*1024*32)
RSYNC_BLOCK_BUFF_SIZE = 33554432
# Files type where file data content can be backed up or restored
REG_FILE = ('r', 'u')

# Dublicate from TAR. PUT ALL THE CONSTANTS in a common file (__init__.py??)
DEFAULT_CHUNK_SIZE = 20000000


class RsyncBackupEngine(BackupEngine):

    def __init__(
            self, compression_algo, dereference_symlink, exclude, main_storage,
            is_windows, encrypt_pass_file=None, dry_run=False,
            chunk_size=DEFAULT_CHUNK_SIZE):
        self.compression_algo = compression_algo
        self.encrypt_pass_file = encrypt_pass_file
        self.dereference_symlink = dereference_symlink
        self.exclude = exclude
        self._main_storage = main_storage
        self.is_windows = is_windows
        self.dry_run = dry_run
        self.chunk_size = chunk_size

    @property
    def main_storage(self):
        """
        :rtype: freezer.storage.storage.Storage
        :return:
        """
        return self._main_storage

    def post_backup(self, backup, manifest):
        self.main_storage.upload_meta_file(backup, manifest)

    def backup_data(self, backup_path, manifest_path):
        """Execute backup using rsync algorithm.

        If an existing rsync meta data is available the backup
        will be incremental, otherwise will be executed a level 0 backup

        :param backup_path:
        :param manifest_path:
        :return:
        """

        LOG.info("Starting RSYNC engine backup data stream")
        fs_path = backup_path
        # max_seg_size = backup_opt.max_segment_size
        file_chunk_index = 0
        file_read_limit = 0
        data_chunk = b''
        LOG.info(
            'Recursively archiving and compressing files from {}'.format(
                fs_path))

        # Generate rsync meta file abs path
        # manifest_path = '{0}/{1}'.format(
        #    backup_opt.work_dir, manifest_path)

        # GET THE BACKUP LEVEL FOR THIS SESSION
        # new_level = int(manifest_path.rsplit('_')[-1])
        # Retrieve previous backup meta, write it on disk and return the
        # abs path.
        # GET THE PREVIOUS RSYNC METADATA HERE!!!!
        # old_rsync_meta = rsync_get_previous_incremental(
        #    backup_opt, remote_manifest_meta)
        # if backup_opt.max_level or backup_opt.always_level:
        #     if new_level == 0:
        #         old_rsync_meta = {}


        raise Exception(self._main_storage.incremental_engine)
        for file_block in self.get_sign_delta(
                fs_path, manifest_path, self.exclude):
            if len(file_block) == 0:
                continue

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

        backup_queue.put(({False: False}))


    """
    tar_command = tar_builders.TarCommandBuilder(
        backup_path, self.compression_algo, self.is_windows)
    if self.encrypt_pass_file:
        tar_command.set_encryption(self.encrypt_pass_file)
    if self.dereference_symlink:
        tar_command.set_dereference(self.dereference_symlink)
    tar_command.set_exclude(self.exclude)
    tar_command.set_listed_incremental(manifest_path)

    command = tar_command.build()

    logging.info("Execution command: \n{}".format(command))

        tar_process = subprocess.Popen(command, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, shell=True)
        read_pipe = tar_process.stdout
        tar_chunk = read_pipe.read(self.chunk_size)
        while tar_chunk:
            yield tar_chunk
            tar_chunk = read_pipe.read(self.chunk_size)
        tar_err = tar_process.communicate()[1]
        if 'error' in tar_err.lower():
            logging.exception('[*] Backup error: {0}'.format(tar_err))
            sys.exit(1)
        if tar_process.returncode:
            logging.error('[*] Backup return code is not 0')
            sys.exit(1)
        logging.info("Tar engine streaming end")
    """

    def rsync_gen_delta(self, file_path_fd, old_file_meta):
        """Get rsync delta for file descriptor provided as arg.

        :param file_path_fd:
        :param old_file_meta:
        :return:
        """

        if not old_file_meta:
            raise StopIteration

        # If the ctime or mtime has changed, the delta is computed
        # data block is returned
        len_deltas = 0
        old_signature = old_file_meta['signature']
        # Get changed blocks index only
        all_changed_indexes = cStringIO()
        file_path_fd.seek(0)
        previous_index = -1
        modified_blocks = []
        for block_index in pyrsync.rsyncdelta(
                file_path_fd,
                (old_signature[0], old_signature[1]),
                RSYNC_BLOCK_SIZE):

            previous_index += 1
            if not isinstance(block_index, int):
                len_deltas += len(block_index)
                #print "LEN DELTAS IN LOOP: {}".format(len(block_index))
                # previous_index_list.append(str(previous_index))
                all_changed_indexes.write(b'\00{}'.format(previous_index))
                modified_blocks.append(previous_index)

        # Yield the total length data changed blocks
        yield b'\00' + str(len_deltas)
        previous_index_str = all_changed_indexes.getvalue() + b'\00'
        print "PREVIOUS INDEX LIST: ", repr(previous_index_str)
        len_previous_index_str = len(previous_index_str) + 1
        # Yield the length of the string that contain all the indexes
        yield str(len_previous_index_str) + b'\00'
        # Yield string containing all the indexes separated by \00
        yield previous_index_str
        print "LEN DELTAS: ", repr(len_deltas)
        print "LEN PREVIOUS INDEX STR: ", repr(len_previous_index_str)

        # Get blocks of changed data
        file_path_fd.seek(0)
        for block_index in modified_blocks:
            offset = block_index * RSYNC_BLOCK_SIZE
            file_path_fd.seek(offset)
            yield file_path_fd.read(RSYNC_BLOCK_SIZE)

    def is_file_modified(self, old_file_meta, file_meta):
        """Check for changes on inode or file data

        :param old_file_meta: meta data of the previous backup execution
        :param file_meta: meta data of the current backup execution
        :return: True if the file changed, False otherwise
        """

        # Get mtime and ctime from previous backup execution
        old_file_mtime = old_file_meta['inode']['mtime']
        old_file_ctime = old_file_meta['inode']['ctime']
        fs_index_file_mtime = file_meta['inode']['mtime']
        fs_index_file_ctime = file_meta['inode']['ctime']

        # Check if new ctime/mtime is different from the current one
        file_change_flag = None
        if old_file_mtime != fs_index_file_mtime:
            file_change_flag = True
        elif old_file_ctime != fs_index_file_ctime:
            file_change_flag = True

        return file_change_flag

    def make_reg_file(
            self, size, file_path, read_pipe, data_chunk,
            decompress_obj, flushed, level_id):
        """Create the regular file and write data on it.

        :param size:
        :param file_path:
        :param read_pipe:
        :param data_chunk:
        :param decompress_obj:
        :param flushed:
        :param level_id:
        :return:
        """

        # File is created. If size is 0, no content is written and the
        # function return
        fd_curr_file = open(file_path, 'a+b')
        fd_curr_file.seek(0)

        if level_id == '0000':
            while size:
                written_data = min(len(data_chunk), size)
                fd_curr_file.write(data_chunk[:written_data])
                data_chunk = data_chunk[written_data:]
                size -= written_data
                if size > 0 and not flushed:
                    try:
                        data_chunk += decompress_obj.decompress(
                            read_pipe.recv_bytes())
                    except EOFError:
                        logging.info(
                            "[*] EOF from pipe. Flushing buffer.")
                        data_chunk += decompress_obj.flush()
                        flushed = True
                        continue
                elif flushed:
                    break
        elif level_id == '1111':
            # Searching for:
            # - the block incremental header string
            # - len of all the changed blocks
            # - len of the index string
            offset_match = re.search(r'^(\00(\d+?)\00(\d+?)\00)', data_chunk)

            print "OFFSET MATCH: {}".format(offset_match)
            if offset_match:
                offset_size = len(offset_match.group(1))
                len_deltas = int(offset_match.group(2))
                len_offset_str = int(offset_match.group(3))

                no_of_blocks, reminder = divmod(len_deltas, RSYNC_BLOCK_SIZE)
                print "OFFSET SIZE: {}".format(offset_size)
                print "LEN DELTAS: {}".format(len_deltas)
                print "LEN OFFSET STR: {}".format(len_offset_str)
                if len_deltas > 0:
                    block_indexes = data_chunk[
                        offset_size: offset_size + len_offset_str]
                    data_chunk = data_chunk[offset_size + len(block_indexes):]
                    blocks_offsets = filter(None, block_indexes.split('\00'))
                    print "BLOCKS OFFSETS: {}".format(blocks_offsets)
                    # Get all the block index offset from
                    for block_index in blocks_offsets:
                        print "BLOCK INDEX {}".format(block_index)
                        while len(data_chunk) < RSYNC_BLOCK_SIZE:
                            print "DATA CHUNK SMALLER THEN: {} {}".format(
                                len(data_chunk), RSYNC_BLOCK_SIZE)
                            try:
                                data_chunk += decompress_obj.decompress(
                                    read_pipe.recv_bytes())
                            except EOFError:
                                logging.info(
                                    "[*] EOF from pipe. Flushing buffer.")
                                data_chunk += decompress_obj.flush()
                                break

                        offset = int(block_index) * RSYNC_BLOCK_SIZE
                        fd_curr_file.seek(offset)
                        # print repr(data_chunk[:RSYNC_BLOCK_SIZE])
                        fd_curr_file.write(data_chunk[:RSYNC_BLOCK_SIZE])
                        data_chunk = data_chunk[RSYNC_BLOCK_SIZE:]

                    if reminder:
                        # print repr(data_chunk[:reminder])
                        fd_curr_file.write(data_chunk[:reminder])
                        data_chunk = data_chunk[reminder:]

        fd_curr_file.close()
        return data_chunk

    def set_inode(self, uname, gname, mtime, name):
        """Set the file inode fields according to the provided args.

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

    def get_file_type(self, file_mode, fs_path):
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
            return 'l', os.readlink(fs_path)
        if stat.S_ISCHR(file_mode):
            return 'c', ''
        if stat.S_ISBLK(file_mode):
            return 'b', ''
        if stat.S_ISFIFO(file_mode):
            return 'p', ''
        if stat.S_ISSOCK(file_mode):
            return 's', ''

        return 'u', ''

    def rsync_restore(
            self, restore_abs_path, read_pipe,
            current_backup_name, dry_run=False):
        """Restore the provided file into restore_abs_path.

        Decrypt the file if backup_opt_dict.encrypt_pass_file key is provided.
        Freezer rsync header data structure:

            header_len, RSYNC_DATA_STRUCT_VERSION, file_mode,
            os_stat.st_uid, os_stat.st_gid, os_stat.st_size,
            mtime, ctime, uname, gname, file_type, linkname

        :param restore_abs_path:
        :param read_pipe:
        :param current_backup_name:
        :param dry_run:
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
        decompress_obj = zlib.decompressobj()
        data_chunk_compressed = read_pipe.recv_bytes()
        data_chunk = decompress_obj.decompress(data_chunk_compressed)
        header_str = r'^(\d{1,})\00'
        flushed = False

        current_backup_level = int(current_backup_name.rsplit('_')[-1])

        while True:
            header_match = re.search(header_str, data_chunk)
            if not header_match and not flushed:
                try:
                    data_chunk += decompress_obj.decompress(
                        read_pipe.recv_bytes())
                    continue
                except EOFError:
                    logging.info(
                        "[*] EOFError: Pipe closed. Flushing buffer...")
                    data_chunk += decompress_obj.flush()
                    flushed = True

            if data_chunk and header_match:
                header_len = int(header_match.group(1))
                if header_len > len(data_chunk) and not flushed:
                    try:
                        data_chunk += decompress_obj.decompress(
                            read_pipe.recv_bytes())
                    except EOFError:
                        logging.info(
                            "[*] End of File: Pipe closed. Flushing the buffer.")
                        data_chunk += decompress_obj.flush()
                        flushed = True

                header = data_chunk[:header_len]
                header_list = header.split('\00')
                data_chunk = data_chunk[header_len:]
                data_chunk = make_files(
                    header_list, restore_abs_path, read_pipe,
                    data_chunk, dry_run, decompress_obj, flushed,
                    current_backup_level)
            else:
                logging.info('[*] No more data available...')
                break

    def gen_file_header(self, file_path, inode_str_struct):
        """Generate file header for rsync binary data file

        :param file_path: file path
        :param inode_str_struct: file binary string including inode data
        :return: chunk of binary data to be processed on the next iteration
        """

        start_of_block = b'\00{}\00'.format(file_path)
        header_size = len(start_of_block) + len(inode_str_struct)
        header_size += len(str(header_size))
        file_header = b'{}{}{}'.format(
            header_size, start_of_block, inode_str_struct)
        len_file_header = len(file_header)

        if header_size != len_file_header:
            file_header_list = file_header.split('\00')
            file_header_list = file_header_list[1:]
            file_header_list.insert(0, str(len_file_header))
            file_header = '\00'.join(file_header_list)

        return file_header

    def make_files(
            self, header_list, restore_abs_path, read_pipe,
            data_chunk, dry_run, decompress_obj, flushed,
            current_backup_level):
        """
        Header list binary structure:

        header_len, file_abs_path, RSYNC_DATA_STRUCT_VERSION, file_mode,
        os_stat.st_uid, os_stat.st_gid, os_stat.st_size,
        mtime, ctime, uname, gname, file_type, linkname, rsync_block_size


        :param header_list:
        :param restore_abs_path:
        :param read_pipe:
        :param data_chunk:
        :param dry_run:
        :param decompress_obj:
        :param flushed:
        :return:
        """

        # Dry ryn still not implemented
        if dry_run:
            raise NotImplementedError('[*] Dry run not yet implemented')

        # header_len = header_list[0]
        file_path = header_list[1]
        # data_ver = header_list[2]
        file_mode = header_list[3]
        # uid = header_list[4]
        # gid = header_list[5]
        size = header_list[6]
        mtime = header_list[7]
        # ctime = header_list[8]
        uname = header_list[9]
        gname = header_list[10]
        file_type = header_list[11]
        link_name = header_list[12]
        # inumber = header_list[13]
        # nlink = header_list[14]
        devminor = header_list[15]
        devmajor = header_list[16]
        # rsync_block_size = header_list[17]
        level_id = header_list[18]

        # Data format conversion
        file_mode = int(file_mode)
        size = int(size)
        mtime = int(mtime)
        file_abs_path = '{0}/{1}'.format(restore_abs_path, file_path)

        if not os.path.isdir(file_abs_path) and \
                os.path.exists(file_abs_path) and current_backup_level == 0:
            os.unlink(file_abs_path)

        if file_type in REG_FILE:
            data_chunk = make_reg_file(
                size, file_abs_path, read_pipe, data_chunk,
                decompress_obj, flushed, level_id)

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
        # elif file_type == 'l':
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

    def get_file_struct(self, fs_path, new_level=0):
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
                'lname': lname,
                'rsync_block_size': rsync_block_size
                }
            }

        :param fs_path: file abs path
        :return: file data structure
        """

        # Get file inode information, whether the file is a regular
        # file or a symbolic link
        try:
            os_stat = os.lstat(fs_path)
        except (OSError, IOError) as error:
            raise Exception('[*] Error on file stat: {}'.format(error))

        file_mode = os_stat.st_mode
        # Get file type. If file type is a link it returns also the
        # file pointed by the link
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

        level_id = '0000'
        if new_level != 0:
            level_id = '1111'

        # build file meta data as dictionary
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
                'lname': lname,
                'rsync_block_size': RSYNC_BLOCK_SIZE,
                'level_id': level_id}}

        # build file meta data as binary string
        inode_bin_str = (
            b'{}\00{}\00{}\00{}\00{}'
            b'\00{}\00{}\00{}\00{}\00{}'
            b'\00{}\00{}\00{}\00{}\00{}\00{}\00{}').format(
                RSYNC_DATA_STRUCT_VERSION, file_mode,
                uid, gid, size, mtime, ctime, uname, gname,
                file_type, lname, inumber, nlink, devminor, devmajor,
                RSYNC_BLOCK_SIZE, level_id)

        return inode_dict, inode_bin_str

    def get_sign_delta(self, fs_path, exclude=None,
                       old_fs_meta=None, new_level=0):
        """Compute the file or fs tree path signatures.

        :param fs_path:
        :param old_fs_meta:
        :param new_meta_out:
        :param exclude:
        :param new_level:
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
            'rsync_struct_ver': RSYNC_DATA_STRUCT_VERSION,
            'rsync_block_size': RSYNC_BLOCK_SIZE}

        backup_size_on_disk = 0
        backup_size_compressed = 0
        compress_obj = zlib.compressobj(8)

        if not old_fs_meta:
            old_fs_meta = {}

        if os.path.isdir(fs_path):
            # If given path is a directory, change cwd to path to backup
            os.chdir(fs_path)
            for root, dirs, files in os.walk(fs_path):
                rel_path = os.path.relpath(root, fs_path)

                # Get file meta struct as dict and binary string
                inode_dict_struct, inode_str_struct = get_file_struct(
                    rel_path, new_level)
                if inode_dict_struct is False:
                    continue

                files_meta['directories'][root] = inode_dict_struct
                backup_size_on_disk += os.path.getsize(rel_path)
                file_header = gen_file_header(rel_path, inode_str_struct)
                compressed_block = compress_obj.compress(file_header)
                backup_size_compressed += len(compressed_block)

                # Only for debug, please remove
                # compressed_block = file_header
                yield compressed_block

                # Check if exclude is in filename. If it is, log the file
                # exclusion and continue to the next iteration.
                if exclude:
                    files = [name for name in files if exclude not in name]
                    if files:
                        logging.warning(
                            ('[*] Excluding files containing in the '
                             'name: {}'.format(exclude)))

                for name in files:
                    file_path = os.path.join(root, name)
                    rel_path = os.path.relpath(file_path, fs_path)
                    inode_dict_struct, inode_str_struct = get_file_struct(
                        rel_path, new_level)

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
                                    file_path_fd, RSYNC_BLOCK_SIZE)})
                        else:
                            # Stat the file to be sure it's not a broken link
                            if os.path.lexists(rel_path):
                                if not os.path.exists(rel_path):
                                    raise IOError

                            files_meta['files'][rel_path].update(
                                {'signature': [[], []]})

                        # As pyrsync functions run thorough the file descriptor
                        # we need to set the set the pointer to the fd to 0.
                        # Backup file data content only if the file type is
                        # regular or unknown
                        if old_fs_meta:
                            old_file_meta = old_fs_meta['files'].get(rel_path)
                            if old_file_meta and is_file_modified(
                                    old_file_meta, files_meta['files'][rel_path]):
                                print "FILE IS MODIFIED: {}".format(rel_path)
                                # If old_fs_path is provided, it checks
                                # if old file mtime or ctime are different then
                                # the new ones
                                compressed_block = compress_obj.compress(
                                    file_header)
                                backup_size_compressed += len(compressed_block)
                                # Only for debug, please remove
                                # compressed_block = file_header
                                yield compressed_block
                                if inode_dict_struct['inode']['ftype'] in REG_FILE:
                                    file_path_fd.seek(0)
                                    for data_block in rsync_gen_delta(
                                            file_path_fd, old_file_meta):
                                        file_size += len(data_block)
                                        print "LEN DATA_BLOCK in FOR LOOP - ITERABLE RETURNED BY RSYNC_GEN_DELTA: {}".format(len(data_block))
                                        compressed_block = compress_obj.compress(
                                            data_block)
                                        backup_size_compressed += len(
                                            compressed_block)
                                        # Only for debug, please remove
                                        # compressed_block = data_block
                                        yield compressed_block
                        else:
                            # If old_fs_path is provided, it checks
                            # if old file mtime or ctime are different
                            # then the new ones
                            compressed_block = compress_obj.compress(file_header)
                            backup_size_compressed += len(compressed_block)
                            # Only for debug, please remove
                            # compressed_block = file_header
                            yield compressed_block
                            print "NEW FILE: {}".format(rel_path)
                            if inode_dict_struct['inode']['ftype'] in REG_FILE:
                                file_path_fd.seek(0)
                                data_block = file_path_fd.read(
                                    RSYNC_BLOCK_BUFF_SIZE)
                                while data_block:
                                    if not data_block:
                                        break
                                    compressed_block = compress_obj.compress(
                                        data_block)
                                    file_size += len(data_block)
                                    backup_size_compressed += len(
                                        compressed_block)
                                    # Only for debug, please remove
                                    # compressed_block = data_block
                                    yield compressed_block
                                    data_block = file_path_fd.read(
                                        RSYNC_BLOCK_BUFF_SIZE)

                        files_meta['files'][rel_path]['file_data_len'] = file_size
                        if inode_dict_struct['inode']['ftype'] in REG_FILE:
                            file_path_fd.close()
                    except (IOError, OSError) as error:
                        logging.warning('[*] IO or OS Error: {}'.format(error))
                        if os.path.lexists(rel_path):
                            logging.warning(
                                '[*] Broken link at: {}'.format(rel_path))
                            files_meta['broken_links'].append(rel_path)
        else:
            try:
                inode_dict_struct, inode_str_struct = get_file_struct(
                    fs_path, new_level)
                if inode_dict_struct is False:
                    raise IOError
                backup_size_on_disk += inode_dict_struct['inode']['size']
                file_header = gen_file_header(
                    fs_path, inode_str_struct)
                file_size = len(file_header)
                fs_path_fd = open(fs_path, 'rb')

                files_meta['files'][fs_path] = inode_dict_struct
                if inode_dict_struct['inode']['ftype'] in REG_FILE:
                    files_meta['files'][fs_path].update(
                        {'signature': pyrsync.blockchecksums(
                            fs_path_fd, RSYNC_BLOCK_SIZE)})
                else:
                    # Stat the file to be sure it's not a broken link
                    if os.path.lexists(fs_path):
                        if not os.path.exists(fs_path):
                            raise IOError

                    files_meta['files'][fs_path].update(
                        {'signature': [[], []]})

                fs_path_fd.seek(0)

                if old_fs_meta:
                    old_file_meta = old_fs_meta['files'].get(fs_path)
                    if old_file_meta and is_file_modified(
                            old_file_meta, files_meta['files'][fs_path]):
                        # If old_fs_path is provided, it checks if old file mtime
                        # or ctime are different then the new ones
                        compressed_block = compress_obj.compress(file_header)
                        backup_size_compressed += len(compressed_block)

                        # Only for debug, please remove
                        # compressed_block = file_header
                        yield compressed_block
                        if inode_dict_struct['inode']['ftype'] in REG_FILE:
                            for data_block in rsync_gen_delta(
                                    fs_path_fd, old_file_meta):
                                file_size += len(data_block)
                                compressed_block = compress_obj.compress(
                                    data_block)
                                backup_size_compressed += len(compressed_block)
                                # Only for debug, please remove
                                # compressed_block = data_block
                                yield compressed_block
                else:
                    # If old_fs_path is provided, it checks if old file mtime
                    # or ctime are different then the new ones
                    compressed_block = compress_obj.compress(file_header)
                    backup_size_compressed += len(compressed_block)

                    # Only for debug, please remove
                    # compressed_block = file_header
                    yield compressed_block
                    if inode_dict_struct['inode']['ftype'] in REG_FILE:
                        # Iterate over the file content, compress yield
                        # the compressed data chunk
                        data_block = fs_path_fd.read(RSYNC_BLOCK_BUFF_SIZE)
                        while data_block:
                            file_size += len(data_block)
                            compressed_block = compress_obj.compress(data_block)
                            backup_size_compressed += len(compressed_block)
                            # Only for debug, please remove
                            # compressed_block = data_block
                            yield compressed_block
                            data_block = fs_path_fd.read(RSYNC_BLOCK_BUFF_SIZE)

                files_meta['files'][fs_path]['file_data_len'] = file_size
                if inode_dict_struct['inode']['ftype'] in REG_FILE:
                    fs_path_fd.close()
            except (IOError, OSError) as error:
                logging.warning('[*] IO or OS Error: {}'.format(error))
                if os.path.lexists(fs_path):
                    logging.warning('[*] Broken link at: {}'.format(fs_path))
                    files_meta['broken_links'].append(fs_path)

        # Flush any compressed buffered data
        flushed_data = compress_obj.flush()
        if flushed_data:
            backup_size_compressed += len(flushed_data)
            yield flushed_data

        # General metrics to be uploaded to the API and/or media storage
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

        # Compress meta data file
        # Write meta data to disk as JSON
        compressed_json_meta = zlib.compress(json.dumps(files_meta))
        new_meta_fd = open(new_meta_out, 'wb')
        new_meta_fd.write(compressed_json_meta)

