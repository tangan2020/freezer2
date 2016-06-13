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
import json
import os
import shutil
import subprocess
import uuid

from freezer.tests.freezer_tempest_plugin.tests.api import base
from tempest import test


BACKUP_BASE_DIR = '/tmp/freezer-test-backup-source'
RESTORE_BASE_DIR = '/tmp/freezer-test-backup-restore'
STORAGE_BASE_DIR = '/tmp/freezer-test-backup-local-storage'


def touch(*path):
    """Create a new empty file at the given path.

    Given a series of path components, join them using :code:`os.path.join()`,
    open the corresponding file for writing, and immediately close it. The file
    will be created on disk but will be empty.

    :param path: The path (or series of paths) at which to create the new file.
    """
    open(os.path.join(*path), 'w').close()


class TestFreezerMetadataChecksum(base.BaseFreezerTest):

    def __init__(self, *args, **kwargs):
        super(TestFreezerMetadataChecksum, self).__init__(*args, **kwargs)

    # noinspection PyAttributeOutsideInit
    def setUp(self):
        super(TestFreezerMetadataChecksum, self).setUp()

        # compute scratch directories to use for the test
        test_id = uuid.uuid4().hex
        self.backup_source_dir = os.path.join(BACKUP_BASE_DIR, test_id)
        self.backup_source_sub_dir = os.path.join(
            self.backup_source_dir, 'subdir')
        self.restore_target_dir = os.path.join(RESTORE_BASE_DIR, test_id)
        self.backup_local_storage_dir = os.path.join(STORAGE_BASE_DIR, test_id)
        self.freezer_backup_name = 'freezer-test-backup-checksum-0'

        self.metadata_out = os.path.join(
            self.backup_local_storage_dir,
            self.freezer_backup_name + '.json')

        # clean up any previous test data and create empty directory structure
        shutil.rmtree(self.backup_source_dir, True)
        os.makedirs(self.backup_source_dir)
        os.makedirs(self.backup_source_sub_dir)

        shutil.rmtree(self.restore_target_dir, True)
        os.makedirs(self.restore_target_dir)

        shutil.rmtree(self.backup_local_storage_dir, True)
        os.makedirs(self.backup_local_storage_dir)

        # create a quick directory structure to back up
        for f in ['a', 'b', 'c']:
            touch(self.backup_source_dir, f)

        for f in ['x', 'y', 'z']:
            touch(self.backup_source_sub_dir, f)

        self.environ = super(TestFreezerMetadataChecksum, self).get_environ()

    def tearDown(self):
        super(TestFreezerMetadataChecksum, self).tearDown()

        shutil.rmtree(self.backup_source_dir, True)
        shutil.rmtree(self.restore_target_dir, True)
        shutil.rmtree(self.backup_local_storage_dir)

    @test.attr(type="gate")
    def test_freezer_fs_backup_valid_checksum(self):
        # perform a normal backup, but enable consistency checks and save the
        # metadata to disk
        backup_args = ['freezer-agent',
                       '--path-to-backup',
                       self.backup_source_dir,
                       '--container',
                       self.backup_local_storage_dir,
                       '--backup-name',
                       self.freezer_backup_name,
                       '--storage',
                       'local',
                       '--consistency_check',
                       '--metadata-out',
                       self.metadata_out]

        self.run_subprocess(backup_args, 'Test backup to local storage.')

        # load the stored metadata to retrieve the computed checksum
        with open(self.metadata_out) as f:
            metadata = json.load(f)
            self.assertIn('consistency_checksum', metadata,
                          'Checksum must exist in stored metadata.')

            checksum = metadata['consistency_checksum']
            restore_args = ['freezer-agent',
                            '--action',
                            'restore',
                            '--restore-abs-path',
                            self.restore_target_dir,
                            '--container',
                            self.backup_local_storage_dir,
                            '--backup-name',
                            self.freezer_backup_name,
                            '--storage',
                            'local',
                            '--consistency_checksum',
                            checksum]

            self.run_subprocess(restore_args,
                                'Test restore from local storage with '
                                'computed checksum.')

    @test.attr(type="gate")
    def test_freezer_fs_backup_bad_checksum(self):
        # as above, but we'll ignore the computed checksum
        backup_args = ['freezer-agent',
                       '--path-to-backup',
                       self.backup_source_dir,
                       '--container',
                       self.backup_local_storage_dir,
                       '--backup-name',
                       self.freezer_backup_name,
                       '--storage',
                       'local',
                       '--consistency_check',
                       '--metadata-out',
                       self.metadata_out]

        self.run_subprocess(backup_args, 'Test backup to local storage.')

        # make a failing sha256 checksum (assuming no added path string)
        bad_checksum = '0' * 64

        # attempt to restore using the bad checksum
        restore_args = ['freezer-agent',
                        '--action',
                        'restore',
                        '--restore-abs-path',
                        self.restore_target_dir,
                        '--container',
                        self.backup_local_storage_dir,
                        '--backup-name',
                        self.freezer_backup_name,
                        '--storage',
                        'local',
                        '--consistency_checksum',
                        bad_checksum]

        process = subprocess.Popen(restore_args,
                                   stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE,
                                   env=self.environ, shell=False)
        out, err = process.communicate()

        # make sure the subprocess exist with an error due to checksum mismatch
        message = '{0} Output: {1} Error: {2}'.format(
            'Restore process should fail with checksum error.',
            out, err)
        self.assertEqual(1, process.returncode, message)
        self.assertEqual('', out, message)
        self.assertNotEqual('', err, message)
