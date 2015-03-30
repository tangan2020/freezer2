"""
Copyright 2015 Hewlett-Packard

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
"""
import os
import re
import sys
import uuid
import time
import unittest
import tempfile
import shutil
import random
import hashlib
from copy import copy

lib_path = os.path.abspath(os.path.join('..', '..'))
sys.path.append(lib_path)

from freezer import arguments, main, swift

class BackupScenarioFS(unittest.TestCase):
    def create_tmp_tree(self, path):
        """
        freezer_test_XXXXXX
            <tmp_files>
            ...........
            dir_foo
                <tmp_files>
                ...........
                dir_bar
                    <tmp_files>
                    ...........
                    dir_foobar
                        <tmp_files>
                        ...........
                        dir_barfoo
                            <tmp_files>
                            ...........
                            dir_foofoo
                                <tmp_files>
                                ...........
                                dir_barbar
                                    <tmp_files>
                                    ...........
        """
        dir_path = copy(path)
        #tmp_files = ['foo', 'bar', 'foobar', 'barfoo', 'foofoo', 'barbar', 'hello.lock']
        #tmp_dirs = ['', 'dir_foo', 'dir_bar', 'dir_foobar', 'dir_barfoo', 'dir_foofoo', 'dir_barbar']
        tmp_files = ['foo']
        tmp_dirs = ['']
        self.tmp_files = []
        for fd in tmp_dirs:
            if fd:
                dir_path += os.path.sep + fd
                os.mkdir(dir_path)
            for fn in tmp_files:
                file_path = dir_path + os.path.sep + fn
                with open(file_path, 'w') as handle:
                    handle.write(fn + '\n' + dir_path + '\n')
                    handle.close()
                self.tmp_files.append(file_path)

    def hashfile(self, filepath):
        """
        Get GIT style sha1 hash for a file
        """
        filesize_bytes = os.path.getsize(filepath)
        hash_obj = hashlib.sha1()
        hash_obj.update(("blob %u\0" % filesize_bytes).encode('utf-8'))
        with open(filepath, 'rb') as handle:
            hash_obj.update(handle.read())
        return hash_obj.hexdigest()

    def snap_tmp_tree_sha1(self, file_list):
        """
        """
        hash_dict = {}
        for file_name in file_list:
            if os.path.isfile(file_name):
                hash_dict[file_name] = self.hashfile(file_name)
        return hash_dict

    def damage_tmp_tree(self, tmp_files):
        """
        Delete and modify random files from the tree file structure
        """
        # Delete some file
        tmp_files = copy(tmp_files)
        counter = 0
        while (counter < 0):
            fn = random.choice(tmp_files)
            if fn not in self.tmp_deleted:
                os.unlink(fn)
                self.tmp_deleted.append(fn)
                counter += 1
        # Change the content of a couple files
        counter = 0
        while (counter < 1):
            remaining = list()
            fn = random.choice(tmp_files)
            if fn not in self.tmp_deleted:
                f = open(fn, 'w')
                f.write('text changed {}\n'.format(uuid.uuid4()))
                f.close()
                self.tmp_modified.append(fn)
                counter += 1

    def setUp(self):
        self.tmp_files = []
        self.tmp_deleted = []
        self.tmp_modified = []
        self.tmp_path = tempfile.mkdtemp(prefix='freezer_test_')
        self.create_tmp_tree(self.tmp_path)

    def tearDown(self):
        # shutil.rmtree(self.tmp_path)
        pass

    def test_utils_methods(self):
        """
        Test functions that manipulate the files
        """
        dict_1 = self.snap_tmp_tree_sha1(self.tmp_files)
        self.damage_tmp_tree(self.tmp_files)
        dict_2 = self.snap_tmp_tree_sha1(self.tmp_files)
        self.assertEqual(len(self.tmp_files), len(dict_1))
        self.assertEqual(len(dict_1), len(self.tmp_deleted) + len(dict_2))
        for key in self.tmp_files:
            if key in self.tmp_deleted:
                self.assertFalse(os.path.isfile(key))
                self.assertFalse(key in dict_2)
            elif key in self.tmp_modified:
                self.assertTrue(os.path.isfile(key))
                self.assertNotEqual(key + dict_1[key], key + dict_2[key])
            else:
                self.assertTrue(os.path.isfile(key))
                self.assertEqual(key + dict_1[key], key + dict_2[key])

    def test_no_lvm_level0(self):
        """
        Maximum level filesystem backup

        freezerc --action backup
                 --path-to-backup /var/log
                 --backup-name rsync-var-log-test-XX
                 --container var-log-test-XX
        """
        # Set arguments
        test_args = {
            #'proxy' : '',
            'action' : 'backup',
            'src_file' : copy(self.tmp_path),
            'backup_name' : str(uuid.uuid4()),
            'container' : str(uuid.uuid4())
        }
        (backup_args, _) = arguments.backup_arguments(test_args)
        self.assertEqual(backup_args.mode, 'fs')
        self.assertEqual(backup_args.max_backup_level, 0)
        main.freezer_main(backup_args)
        backup_args = swift.get_containers_list(backup_args)
        name_list = [item['name'] for item in backup_args.containers_list]
        self.assertTrue(backup_args.container in name_list)
        self.assertTrue(backup_args.container_segments in name_list)
        fdict_before = self.snap_tmp_tree_sha1(self.tmp_files)
        self.damage_tmp_tree(self.tmp_files)
        # Restore
        test_args = {
            #'proxy' : '',
            'action' : 'restore',
            'restore_abs_path' : copy(self.tmp_path),
            'backup_name' : copy(backup_args.backup_name),
            'container' : copy(backup_args.container)
        }
        (restore_args, _) = arguments.backup_arguments(test_args)
        self.assertEqual(backup_args.mode, 'fs')
        main.freezer_main(restore_args)
        fdict_after = self.snap_tmp_tree_sha1(self.tmp_files)
        self.assertEqual(len(self.tmp_files), len(fdict_before))
        self.assertEqual(len(self.tmp_files), len(fdict_after))
        for key in self.tmp_files:
            self.assertTrue(os.path.isfile(key))
            self.assertEqual(key + fdict_before[key], key + fdict_after[key])

    def test_lvm_level0(self):
        """
        LVM snapshot filesystem backup

        freezerc --action backup
                 --lvm-srcvol /dev/freezer-test1-volgroup/freezer-test1-vol
                 --lvm-dirmount /tmp/freezer-test-lvm-snapshot
                 --lvm-volgroup freezer-test1-volgroup
                 --lvm-snapsize 1M
                 --file-to-backup /mnt/freezer-test-lvm/lvm_test_XXXX/
                 --container UUID
                 --exclude "\*.lock"
                 --backup-name UUID
        """
        # Set arguments
        lvm_path = '/mnt/freezer-test-lvm'
        self.tmp_path = tempfile.mkdtemp(prefix='lvm_test_', dir=lvm_path)
        self.create_tmp_tree(self.tmp_path)
        test_args = {
            #'proxy' : '',
            'action' : 'backup',
            'lvm_srcvol' : '/dev/freezer-test1-volgroup/freezer-test1-vol',
            'lvm_dirmount' : '/tmp/freezer-test-lvm-snapshot',
            'lvm_volgroup' : 'freezer-test1-volgroup',
            'lvm_snapsize' : '1M',
            'exclude' : '*.lock',
            'src_file' : copy(self.tmp_path),
            'backup_name' : str(uuid.uuid4()),
            'container' : str(uuid.uuid4())
        }
        (backup_args, _) = arguments.backup_arguments(test_args)
        # Make sure default value for MODE is filesystem
        self.assertEqual(backup_args.mode, 'fs')
        # Check that if not explicitly defined the MAX-BACKUP is 0
        self.assertEqual(backup_args.max_backup_level, 0)
        # Call the actual BACKUP
        main.freezer_main(backup_args)
        # Retrieve a list of all container data on Swift
        backup_args = swift.get_containers_list(backup_args)
        # Filter only the container names from all other data
        name_list = [item['name'] for item in backup_args.containers_list]
        # Amke sure that we have created a container with the desired name
        # in Swift
        self.assertTrue(backup_args.container in name_list)
        # Ensure that the SEGMENTS container is found on Swift as well
        self.assertTrue(backup_args.container_segments in name_list)
        # Create a file => SAH1 hash dictionary that will recored file
        # hashes before any files being modified or deleted
        fdict_before = self.snap_tmp_tree_sha1(self.tmp_files)
        # Delete and modify random files in the test directory
        # structure
        self.damage_tmp_tree(self.tmp_files)
        # RESTORE section
        # Create RESTORE action dictionary to be passed to
        # arguments.backup_arguments() they will emulate the
        # command line arguments
        test_args = {
            #'proxy' : '',
            'action' : 'restore',
            'restore_abs_path' : copy(self.tmp_path),
            'backup_name' : copy(backup_args.backup_name),
            'container' : copy(backup_args.container)
        }
        (restore_args, _) = arguments.backup_arguments(test_args)
        self.assertEqual(restore_args.mode, 'fs')
        # Call RESTORE on Freezer code base
        main.freezer_main(restore_args)
        fdict_after = self.snap_tmp_tree_sha1(self.tmp_files)
        self.assertEqual(len(self.tmp_files), len(fdict_before))
        # Check if cout of all original files match recovered files
        # plus the number of deleted .LOCK files which were not restored
        self.assertEqual(len(self.tmp_files), len(fdict_after) +
            len([x for x in self.tmp_deleted if x.endswith('.lock')]))
        for key in self.tmp_files:
            if key.endswith('.lock') and key in self.tmp_deleted:
                self.assertFalse(os.path.isfile(key))
            elif key.endswith('.lock') and key in self.tmp_modified:
                self.assertNotEqual(key + fdict_before[key], key + fdict_after[key])
            else:
                self.assertTrue(os.path.isfile(key))
                self.assertEqual(key + fdict_before[key], key + fdict_after[key])

    def test_lvm_incremental_level30(self):
        """
        Incremental LVM snapshots filesystem backup

        freezerc --action backup
                 --lvm-srcvol /dev/freezer-test1-volgroup/freezer-test1-vol
                 --lvm-dirmount /tmp/freezer-test-lvm-snapshot
                 --lvm-volgroup freezer-test1-volgroup
                 --lvm-snapsize 1M
                 --file-to-backup /mnt/freezer-test-lvm/lvm_test_XXXX/
                 --container UUID
                 --exclude "\*.lock"
                 --backup-name UUID
                 --max-level 30
        """
        # Set arguments
        lvm_path = '/mnt/freezer-test-lvm'
        self.tmp_path = tempfile.mkdtemp(prefix='lvm_test_', dir=lvm_path)
        self.create_tmp_tree(self.tmp_path)
        max_level = 5
        test_args = {
            #'proxy' : '',
            'action' : 'backup',
            'lvm_srcvol' : '/dev/freezer-test1-volgroup/freezer-test1-vol',
            'lvm_dirmount' : '/tmp/freezer-test-lvm-snapshot',
            'lvm_volgroup' : 'freezer-test1-volgroup',
            'lvm_snapsize' : '1M',
            #'exclude' : '*.lock',
            'src_file' : copy(self.tmp_path),
            'backup_name' : str(uuid.uuid4()),
            'container' : str(uuid.uuid4()),
            'max_backup_level' : max_level
        }
        (backup_args, _) = arguments.backup_arguments(test_args)
        # Make sure default value for MODE is filesystem
        self.assertEqual(backup_args.mode, 'fs')
        # Check that if not explicitly defined the MAX-BACKUP is set properly
        self.assertEqual(backup_args.max_backup_level, max_level)
        print '\n#### BACKUP_NAME:', backup_args.backup_name
        print '\n#### CONTAINER:', backup_args.container

        fdict_before = []
        i = 0
        while len(fdict_before) < max_level:
            fdict_before.append(
                self.snap_tmp_tree_sha1(self.tmp_files)
                )
            main.freezer_main(backup_args)
            print '\n*** BEFORE BACKUP LEVEL', i, '***'
            print open(self.tmp_path + os.path.sep + 'foo', 'r').read()
            self.damage_tmp_tree(self.tmp_files)
            time.sleep(5)
            i += 1

        backup_args = swift.get_container_content(backup_args)
        # Filter only the container names from all other data
        name_list = [item['name'] for item in backup_args.remote_obj_list]
        counter = 0
        while counter < max_level:
            found_objects = [obj for obj in name_list if obj.endswith('_%s' % counter)]
            objects_str = ' '.join(found_objects)
            print '\n', objects_str
            self.assertEqual('%s(%s)' % (objects_str,
                len(found_objects)), objects_str + '(2)')
            found_objects = sorted(found_objects)
            self.assertEqual(found_objects[1], found_objects[0][-len(found_objects[1]):])
            counter += 1

        i = -1
        for j in range(max_level):
            print '\n::::::::::::::::::::::', j, '::::::::::::::::::::::::'
            for i in range(max_level):
                restore_level = i #random.randint(0, max_level)
                restore_epoch = re.findall('(\d{10}?)_%s' % restore_level , ' '.join(name_list))[0]
                restore_epoch = int(restore_epoch) + 1
                restore_date = time.strftime('%Y-%m-%dT%H:%M:%S',
                    time.localtime(int(restore_epoch))
                    )
                print '>>>>>>>>>', restore_level, restore_epoch, restore_date
                #print '\nCMD: ls -l %s' % self.tmp_path
                #print os.system('ls -l ' + self.tmp_path)
                os.unlink(self.tmp_path + os.path.sep + 'foo')
                #print '\nCMD: ls -l %s' % self.tmp_path
                #print os.system('ls -l ' + self.tmp_path)
                # Restore arguments
                test_args = {
                    #'proxy' : '',
                    'action' : 'restore',
                    'restore_abs_path' : copy(self.tmp_path),
                    'backup_name' : copy(backup_args.backup_name),
                    'container' : copy(backup_args.container),
                    'restore_from_date' : restore_date
                }
                (restore_args, _) = arguments.backup_arguments(test_args)
                self.assertEqual(restore_args.mode, 'fs')
                # Call RESTORE on Freezer code base
                main.freezer_main(restore_args)
                fdict_after = self.snap_tmp_tree_sha1(self.tmp_files)
                if len(fdict_after) != len(fdict_before[j]):
                    print '%%%%% File count do not match'
                    continue
                # Check if cout of all original files match recovered files
                # plus the number of deleted .LOCK files which were not restored
                for key in fdict_before[j]:
                    self.assertTrue(os.path.isfile(key))
                    if key + fdict_before[j][key] == key + fdict_after[key]:
                        print '\nRESTORED:', key, fdict_after[key], 'OK'
                        print '\nEXPECTED:', key, fdict_before[j][key], 'OK'
                    else:
                        print '\nRESTORED', key, fdict_after[key], 'FAIL'
                        print '\nEXPECTED', key, fdict_before[j][key], 'FAIL'


if __name__ == '__main__':
    unittest.main()
