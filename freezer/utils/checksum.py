# (C) Copyright 2016 Hewlett Packard Enterprise Development Company LP
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.

import fnmatch
import glob
import hashlib
import os
#from six.moves import cStringIO
import cStringIO
import utils
import scandir

class CheckSum:
    """
    Checksum a file or directory with sha256 or md5 alogrithms.

    This is used by backup and restore jobs to check for backup consistency.

    - **parameters**::
        :param path: the path to the file or directory to checksum
        :type path: string
        :param hasher_type: the hasher algorithm to use for checksum
        :type hasher_type: string
        :param hasher: hasher object for the specified hasher_type
        :type hasher: hashlib oject
        :param blocksize: the size of blocks to read when checksuming
        :type blocksize: integer
        :param exclude_dirs: directories to be excluded for checksum
        :type exclude_dirs: list
        :param exclude_files: files to be excluded for checksum
        :type exclude_files: list
        :param checksum: final result for checksum computing
        :type checksum: string
        :param real_checksum: checksum without filename appended if unique file
        :type real_checksum: string
    """
    hashes = []

    def __init__(self, path, hasher_type='sha256', blocksize=1048576,
            exclude=''):
        """
        Just variables initialization
        """
        self.path = path
        self.set_hasher(hasher_type)
        self.blocksize = blocksize
        self.exclude = exclude
        self.hashes = []
        self.list_files = []

    def set_hasher(self, hasher_type):
        """
        Sets the hasher from hashlib according to the chosen hasher_type.
        Also sets the size of the expected output
        """
        if hasher_type == 'sha256':
            self.hasher = hashlib.sha256()
            self.hasher_size = 64
        elif hasher_type == 'md5':
            self.hasher = hashlib.md5()
            self.hasher_size = 32
        else:
            raise ValueError(
                "Unknown hasher_type for checksum: %s" % hasher_type)

    def get_files_hashes_in_path_bkp(self):
        """
        Walk a directory to find a list of all files on it.
        If path to a single file is given, returns a list with the path to this
        file.
        :return: list
        """
        if os.path.isfile(self.path):
            self.hashes.append(self.get_hash(self.path))
        else:
            print "---------------"
            print self.path
            print self.exclude
            for root, dirs, files in os.walk(self.path, topdown=True):
                if not self.exclude_path(root):
                    for fname in files:
                        f = os.path.join(root,fname)
                        if not self.exclude_path(f):
                            self.hashes.append(self.get_hash(f))

        return self.hashes

    def get_files_hashes_in_path(self):
        print "---------------"
        print self.path
        print self.exclude
        utils.walk_path(self.path,self.exclude,self.get_hash)

    def exclude_path(self,path):
        """
        Determines if the given path is to be excluded according to the exclude
        pattern.
        :param path: path to the file to be tested
        :type path: string
        :return: True if file is to excluded, False otherwise
        """
        return (fnmatch.fnmatch(path,self.exclude) or
                    os.path.basename(path) == self.exclude)



    def get_hash(self,filepath):
        """
        Open filename and calculate its hash.
        Stores this hash in the object list of file hashes
        :param filename: path to file
        :type filename: string
        :return: string containing the hash of the given file
        """
        print filepath
        if os.path.isfile(filepath):
            self.list_files.append(filepath)
            file_hash = self.hashfile(open(filepath,'rb'))
        else:
            fd = cStringIO.StringIO(filepath)
            file_hash = self.hashfile(fd)
        self.hashes.append(file_hash)
        return file_hash

    def hashfile(self, afile):
        """
        Checksum a single file with the chosen algorithm.
        The file is read per chunk.
        :return: string
        """
        buf = afile.read(self.blocksize)
        while len(buf) > 0:
            self.hasher.update(buf)
            buf = afile.read(self.blocksize)
        return self.hasher.hexdigest()

    def compute(self):
        """
        Compute the checksum for the given path.
        If a single file is provided, the result is its checksum concacatenated
        with its name.
        If a directory is provided, the result is the checksum of the list of
        checksum for each file in it.
        :return: string
        """
        self.get_files_hashes_in_path()
        print self.hashes
        fd = cStringIO.StringIO(self.hashes.__str__() + '\n')
        self.checksum = self.hashfile(fd)
        self.real_checksum = self.checksum
        # This appends the filename when checksum was made for a single file.
        # We need to get this when testing the consistency on the moment of
        # restore.
        if len(self.hashes) == 1:
            self.real_checksum = self.hashes[0]
            self.checksum = self.real_checksum + os.path.basename(self.path)
        return self.checksum

    def compare(self, checksum):
        """
        Compute the checksum for the object path and compare with the given
        checksum.
        :return: boolean
        """
        real_checksum = checksum
        if len(checksum) > self.hasher_size:
            real_checksum = checksum[0:self.hasher_size]
            afile = checksum[self.hasher_size:len(checksum)]
            self.path = os.path.join(self.path, afile)
        self.compute()
        return self.real_checksum == real_checksum

CheckSum('/home/ubuntu/tmp').get_files_hashes_in_path()
