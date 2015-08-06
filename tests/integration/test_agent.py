# Copyright 2015 Hewlett-Packard
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# ========================================================================

from copy import copy
import os
import unittest

import common
import uuid


INTEGRATION_DIR = os.path.dirname(os.path.abspath(__file__))
TEST_DIR = os.path.normpath(os.path.join(INTEGRATION_DIR, '..'))
COMMON_DIR = os.path.normpath(os.path.join(TEST_DIR, '..'))
FREEZER_BIN_DIR = os.path.normpath(os.path.join(COMMON_DIR, 'bin'))
FREEZERC = os.path.normpath(os.path.join(FREEZER_BIN_DIR, 'freezerc '))


class TestBackupFSLocalstorage(unittest.TestCase):

    def setUp(self):
        self.source_tree = common.Temp_Tree()
        self.dest_tree = common.Temp_Tree()

    def tearDown(self):
        self.source_tree.cleanup()
        self.dest_tree.cleanup()

    def assertTreesMatch(self):
        self.assertTrue(self.source_tree.is_equal(self.dest_tree))

    def assertTreesMatchNot(self):
        self.assertFalse(self.source_tree.is_equal(self.dest_tree))

    def dict_to_args(self, d):
        arg_string = ''
        for k, v in d.iteritems():
            arg_string += ' --{0} {1}'.format(k.replace('_', '-'), v)
        return arg_string

    def test_trees(self):
        self.assertTreesMatch()
        self.source_tree.add_random_data()
        self.assertTreesMatchNot()

    def test_freezerc_executes(self):
        result = common.execute(FREEZERC + ' -h')
        self.assertIsNotNone(result)

    def test_freezerc_raises_with_wrong_params(self):
        result = common.execute(FREEZERC + ' --blabla', must_fail=True, merge_stderr=True)
        self.assertIn('unrecognized arguments', result)

    def test_backup_1(self):
        self.source_tree.add_random_data()
        self.assertTreesMatchNot()

        with common.Temp_Tree() as storage_dir:
            backup_args = {
                'action': 'backup',
                'mode': 'fs',
                'path_to_backup': self.source_tree.path,
                'container': storage_dir.path,
                'storage': 'local',
                'max_level': '6',
                'max_segment_size': '67108864',
                'backup_name': uuid.uuid4().hex
            }

            restore_args = {
                'action': 'restore',
                'restore_abs_path': self.dest_tree.path,
                'backup_name': copy(backup_args['backup_name']),
                'storage': 'local',
                'container': storage_dir.path
            }
            result = common.execute(FREEZERC + self.dict_to_args(backup_args))
            self.assertIsNotNone(result)
            result = common.execute(FREEZERC + self.dict_to_args(restore_args))
            self.assertIsNotNone(result)
            self.assertTreesMatch()

    def test_backup_ssh(self):
        self.source_tree.add_random_data()
        self.assertTreesMatchNot()

        backup_args = {
            'action': 'backup',
            'mode': 'fs',
            'path_to_backup': self.source_tree.path,
            'max_level': '6',
            'max_segment_size': '67108864',
            'backup_name': uuid.uuid4().hex,
            'storage': 'ssh',
            'container': '/home/vannif/freezer_backup_storage_ssh',
            'ssh_key': '/home/vannif/.ssh/id_rsa',
            'ssh_username': 'vannif',
            'ssh_host': '127.0.0.1'
        }
        restore_args = {
            'action': 'restore',
            'restore_abs_path': self.dest_tree.path,
            'backup_name': copy(backup_args['backup_name']),
            'storage': 'ssh',
            'container': '/home/vannif/freezer_backup_storage_ssh',
            'ssh_key': '/home/vannif/.ssh/id_rsa',
            'ssh_username': 'vannif',
            'ssh_host': '127.0.0.1'
        }
        result = common.execute(FREEZERC + self.dict_to_args(backup_args))
        self.assertIsNotNone(result)
        result = common.execute(FREEZERC + self.dict_to_args(restore_args))
        self.assertIsNotNone(result)
        self.assertTreesMatch()


    def test_backup_ssh_incremental(self):
        self.source_tree.add_random_data()
        self.assertTreesMatchNot()

        backup_args = {
            'action': 'backup',
            'mode': 'fs',
            'path_to_backup': self.source_tree.path,
            'max_level': '6',
            'max_segment_size': '67108864',
            'backup_name': uuid.uuid4().hex,
            'storage': 'ssh',
            'container': '/home/vannif/freezer_backup_storage_ssh',
            'ssh_key': '/home/vannif/.ssh/id_rsa',
            'ssh_username': 'vannif',
            'ssh_host': '127.0.0.1'
        }
        restore_args = {
            'action': 'restore',
            'restore_abs_path': self.dest_tree.path,
            'backup_name': copy(backup_args['backup_name']),
            'storage': 'ssh',
            'container': '/home/vannif/freezer_backup_storage_ssh',
            'ssh_key': '/home/vannif/.ssh/id_rsa',
            'ssh_username': 'vannif',
            'ssh_host': '127.0.0.1'
        }
        result = common.execute(FREEZERC + self.dict_to_args(backup_args))
        self.assertIsNotNone(result)
        result = common.execute(FREEZERC + self.dict_to_args(restore_args))
        self.assertIsNotNone(result)
        self.assertTreesMatch()

        # -- level 1
        self.source_tree.add_random_data()
        self.assertTreesMatchNot()
        result = common.execute(FREEZERC + self.dict_to_args(backup_args))
        self.assertIsNotNone(result)
        result = common.execute(FREEZERC + self.dict_to_args(restore_args))
        self.assertIsNotNone(result)
        self.assertTreesMatch()

        # -- level 2
        self.source_tree.add_random_data()
        self.assertTreesMatchNot()
        result = common.execute(FREEZERC + self.dict_to_args(backup_args))
        self.assertIsNotNone(result)
        result = common.execute(FREEZERC + self.dict_to_args(restore_args))
        self.assertIsNotNone(result)
        self.assertTreesMatch()
