import os, hashlib
from StringIO import StringIO

class CheckSum:

    def __init__(self, path, hasher_type='sha256', blocksize=1048576, exclude_dirs=[], exclude_files=()):
        self.path = path
        self._set_hasher(hasher_type)
        self.blocksize = blocksize
        self.exclude_dirs = exclude_dirs
        self.exclude_files = exclude_files

    def _set_hasher(self,hasher_type):
        if hasher_type == 'sha256':
            self.hasher = hashlib.sha256()
            self.hasher_size = 64

    def get_files_in_path(self):
       if os.path.isfile(self.path):
           return [self.path]
       os.chdir(self.path)

       files = None

       for root, dirs, files in os.walk('.', topdown=True):
            dirs[:] = [d for d in dirs if d not in self.exclude_dirs]
            files[:] = [f for f in files if not f.endswith(self.exclude_files)]
            files = [os.path.join(root, f) for f in files]

       return files

    def hashfile(self, afile):
        buf = afile.read(self.blocksize)
        while len(buf) > 0:
            self.hasher.update(buf)
            buf = afile.read(self.blocksize)
        return self.hasher.hexdigest()


    def get_hashes(self,files):
        hashes = [(self.hashfile(open(fname, 'rb')))
                 for fname in files]
        return hashes

    def compute(self):
        files = self.get_files_in_path()
        hashes = self.get_hashes(files)
        fd = StringIO(hashes)
	self.checksum = self.hashfile(fd)
        self.real_checksum = self.checksum
        # This is to know the checksum was made for a single file.
        # We need to get this when testing the consistency on the moment of restore.
        if len(files) == 1:
            self.checksum = self.real_checksum + os.path.basename((files[0]))
        return self.checksum

    def compare(self,checksum):
        real_checksum = checksum
        if len(checksum) > self.hasher_size:
            real_checksum = checksum[0:self.hasher_size]
            afile = checksum[self.hasher_size:len(checksum)]
            self.path = os.path.join(self.path,afile)
        self.compute()
        return self.real_checksum == real_checksum



