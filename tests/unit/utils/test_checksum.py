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

from mock import Mock, patch
import subprocess
from StringIO import StringIO
import unittest

from freezer.utils.checksum import CheckSum


class TestChecksum(unittest.TestCase):

    def setUp(self):
        self.file = Mock()
        self.dir = Mock()
        self.hello_world_md5sum = "6f5902ac237024bdd0c176cb93063dc4"
        self.hello_world_sha256sum = "a948904f2f0f479b8f8197694b301"\
            "84b0d2ed1c1cd2a1ec0fb85d299a192a447"
        self.fake_file = StringIO("hello world\n")
        self.fake_dir = [('root', ['d1, .git'], ['a', 'b']), ]
        self.dir_files = ['root/a', 'root/b']
        self.exclude = "ro*b"
        self.dir_files_without_excludeds = ['root/a']
        self.dir_hashes = [
            'a948904f2f0f479b8f8197694b30184b0d2ed1c1cd2a1ec0fb85d299a192a447',
            'a948904f2f0f479b8f8197694b30184b0d2ed1c1cd2a1ec0fb85d299a192a447']
        self.dir_compute = 'a98aa9fb4d2e532bcb617d6b3754'\
            'f82e1cec76942f957fd484fda39493b28015'
        self.file_compute = self.hello_world_sha256sum + 'onefile'

    def test_hello_world_checksum_md5(self):
        chksum = CheckSum('nofile', 'md5')
        mdsum = chksum.hashfile(self.fake_file)
        self.assertEqual(self.hello_world_md5sum, mdsum)

    def test_hello_world_checksum_sha256(self):
        chksum = CheckSum('nofile', 'sha256')
        shasum = chksum.hashfile(self.fake_file)
        self.assertEqual(self.hello_world_sha256sum, shasum)

    def test_unknown_hasher_type(self):
        with self.assertRaises(ValueError):
            CheckSum('nope', 'bulshit')

    @patch('freezer.utils.checksum.os.walk')
    @patch('freezer.utils.checksum.os.chdir')
    @patch('freezer.utils.checksum.os.path.isfile')
    def test_get_files_in_path_dir(self, mock_os_path_isfile,
                                   mock_os_chdir, mock_os_walk):
        chksum = CheckSum('onedir')
        mock_os_path_isfile.return_value = False
        mock_os_chdir.return_value = None
        mock_os_walk.return_value = iter(self.fake_dir)
        files = chksum.get_files_in_path()
        self.assertEqual(files, self.dir_files)

    @patch('freezer.utils.checksum.os.walk')
    @patch('freezer.utils.checksum.os.chdir')
    @patch('freezer.utils.checksum.os.path.isfile')
    def test_get_files_in_path_exclude(self, mock_os_path_isfile,
                                       mock_os_chdir, mock_os_walk):
        chksum = CheckSum('onedir', exclude=self.exclude)
        mock_os_path_isfile.return_value = False
        mock_os_chdir.return_value = None
        mock_os_walk.return_value = iter(self.fake_dir)
        print self.exclude
        files = chksum.get_files_in_path()
        self.assertEqual(files, self.dir_files_without_excludeds)

    @patch('freezer.utils.checksum.os.path.isfile')
    def test_get_files_in_path_file(self, mock_os_path_isfile):
        chksum = CheckSum('onefile')
        mock_os_path_isfile.return_value = True
        files = chksum.get_files_in_path()
        self.assertEqual(files, ['onefile'])

    @patch('freezer.utils.checksum.os.path.isfile')
    def test_get_files_in_path_file_not_found(self, mock_os_path_isfile):
        chksum = CheckSum('onefile')
        mock_os_path_isfile.return_value = False
        with self.assertRaises(OSError):
            files = chksum.get_files_in_path()

    @patch('__builtin__.open')
    def test_get_hashes(self, mock_open):
        mock_open.return_value = self.fake_file
        chksum = CheckSum('onedir')
        self.assertEquals(self.dir_hashes, chksum.get_hashes(self.dir_files))

    @patch('freezer.utils.checksum.CheckSum.get_hashes')
    @patch('freezer.utils.checksum.CheckSum.get_files_in_path')
    def test_compute_dir(self, mock_get_files, mock_get_hashes):
        mock_get_files.return_value = self.dir_files
        mock_get_hashes.return_value = self.dir_hashes
        chksum = CheckSum('onedir')
        result = chksum.compute()
        self.assertEquals(self.dir_compute, result)

    @patch('freezer.utils.checksum.CheckSum.get_hashes')
    @patch('freezer.utils.checksum.CheckSum.get_files_in_path')
    def test_compute_file(self, mock_get_files, mock_get_hashes):
        mock_get_files.return_value = ['onefile']
        mock_get_hashes.return_value = [self.hello_world_sha256sum]
        chksum = CheckSum('onedir')
        result = chksum.compute()
        self.assertEquals(self.file_compute, result)

    @patch('freezer.utils.checksum.CheckSum.get_hashes')
    @patch('freezer.utils.checksum.CheckSum.get_files_in_path')
    def test_compare_dir_match(self, mock_get_files, mock_get_hashes):
        mock_get_files.return_value = self.dir_files
        mock_get_hashes.return_value = self.dir_hashes
        chksum = CheckSum('onedir')
        self.assertTrue(chksum.compare(self.dir_compute))

    @patch('freezer.utils.checksum.CheckSum.get_hashes')
    @patch('freezer.utils.checksum.CheckSum.get_files_in_path')
    def test_compare_dir_not_match(self, mock_get_files, mock_get_hashes):
        mock_get_files.return_value = self.dir_files
        mock_get_hashes.return_value = self.dir_hashes
        chksum = CheckSum('onedir')
        self.assertFalse(chksum.compare('badchecksum'))

    @patch('freezer.utils.checksum.CheckSum.get_hashes')
    @patch('freezer.utils.checksum.CheckSum.get_files_in_path')
    def test_compare_file_match(self, mock_get_files, mock_get_hashes):
        mock_get_files.return_value = ['onefile']
        mock_get_hashes.return_value = [self.hello_world_sha256sum]
        chksum = CheckSum('onefile')
        self.assertTrue(chksum.compare(self.file_compute))

    @patch('freezer.utils.checksum.CheckSum.get_hashes')
    @patch('freezer.utils.checksum.CheckSum.get_files_in_path')
    def test_compare_file_not_match(self, mock_get_files, mock_get_hashes):
        mock_get_files.return_value = ['onefile']
        mock_get_hashes.return_value = [self.hello_world_sha256sum]
        chksum = CheckSum('onefile')
        self.assertFalse(chksum.compare('badchecksum'))
