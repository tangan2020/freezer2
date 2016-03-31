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

import hashlib,os
from StringIO import StringIO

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
        :param real_checksum: checksum without file name appended if unique file
        :type real_checksum: string
    """
    def __init__(self, path, hasher_type='sha256', blocksize=1048576, exclude_dirs=[], exclude_files=[]):
        """
        Just variables initialization
        """
        self.path = path
        self.set_hasher(hasher_type)
        self.blocksize = blocksize
        self.exclude_dirs = exclude_dirs
        self.exclude_files = exclude_files

    def set_hasher(self,hasher_type):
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
            raise ValueError("Unknown hasher_type for checksum: %s" % hasher_type)

    def get_files_in_path(self):
       """
       Walk a directory to find a list of all files on it.
       If path to a single file is given, returns a list with the path to this file.
       :return: list
       """
       if os.path.isfile(self.path):
           return [self.path]

       os.chdir(self.path)
       list_files = []

       for root, dirs, files in os.walk('.', topdown=True):
            dirs[:] = [d for d in dirs if d not in self.exclude_dirs]
            files[:] = [f for f in files if not f.endswith(tuple(self.exclude_files))]
            files = [os.path.join(root, f) for f in files]
            for f in files:
                list_files.append(f)
       return list_files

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


    def get_hashes(self,files):
        """
        Returns a list of the checksum for each file in the given list.
        :param files:
        :type files: list
        :return: list
        """
        hashes = [(self.hashfile(open(fname, 'rb')))
                 for fname in files]
        return hashes

    def compute(self):
        """
        Compute the checksum for the given path.
        If a single file is provided, the result is its checksum concacatenated with its name.
        If a directory is provided, the result is the checksum of the list of checksum for each file in it.
        :return: string
        """
        files = self.get_files_in_path()
        hashes = self.get_hashes(files)
        fd = StringIO(hashes.__str__()+'\n')
        self.checksum = self.hashfile(fd)
        self.real_checksum = self.checksum
        # This appends the filename when checksum was made for a single file.
        # We need to get this when testing the consistency on the moment of restore.
        if len(files) == 1:
            self.real_checksum = hashes[0]
            self.checksum = self.real_checksum + os.path.basename((files[0]))
        return self.checksum

    def compare(self,checksum):
        """
        Compute the checksum for the object path and compare with the given checksum
        :return: boolean
        """
        real_checksum = checksum
        if len(checksum) > self.hasher_size:
            real_checksum = checksum[0:self.hasher_size]
            afile = checksum[self.hasher_size:len(checksum)]
            self.path = os.path.join(self.path,afile)
        self.compute()
        return self.real_checksum == real_checksum


