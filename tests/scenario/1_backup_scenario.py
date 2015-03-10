#!/usr/bin/env python



import os, sys
lib_path = os.path.abspath(os.path.join('..', '..'))
sys.path.append(lib_path)

from freezer import arguments, main, swift
import uuid
import unittest
import tempfile
import shutil
import random
import hashlib
from copy import copy

class BackupScenario(unittest.TestCase):
    def create_tmp_tree(self, path):
        '''
        freezer_test_XXXXXX
                          |-dir_foo
                          |       |-dir_bar
                          |       |       |-foo
                          |       |       |-bar
                          |       |       |-foobar
                          |       |-foo
                          |       |-bar
                          |       |-foobar
                          |-foo
                          |-bar
                          |-foobar
        '''
        dir_path = copy(path)
        tmp_files = ['foo', 'bar', 'foobar']
        tmp_dirs = ['', 'dir_foo', 'dir_bar']
        for fd in tmp_dirs:
            if fd:
                dir_path += os.path.sep + fd
                os.mkdir(dir_path)
            for fn in tmp_files:
                file_path = dir_path + os.path.sep + fn
                fh = open(file_path, 'w')
                fh.write(fn + '\n' + dir_path + '\n')
                fh.close()
                self.tmp_files.append(file_path)

    def hashfile(self, filepath):
        filesize_bytes = os.path.getsize(filepath)
        s = hashlib.sha1()
        s.update(("blob %u\0" % filesize_bytes).encode('utf-8'))
        with open(filepath, 'rb') as f:
            s.update(f.read())
        return s.hexdigest()

    def snap_tmp_tree_sha1(self, file_list):
        hash_dict = {}
        for fn in file_list:
            if os.path.isfile(fn):
                hash_dict[fn] = self.hashfile(fn)
        return hash_dict

    def damage_tmp_tree(self, tmp_files):
        # Delete 1 file
        fn = random.choice(tmp_files)
        os.unlink(fn)
        tmp_files.remove(fn)
        self.tmp_deleted.append(fn)
        # Change the content of 3 files
        for nfile in range(3):
            fn = random.choice(tmp_files)
            f = open(fn, 'w')
            f.write('foofoo\n')
            f.close()
            self.tmp_modified.append(fn)

    def label_print(self, msg):
        hr_line = 60 * '='
        print ''
        print hr_line
        print msg
        print hr_line

    def setUp(self):
        backup_args, parser = arguments.backup_arguments()
        # print 3*'>', backup_args.__dict__
        # parser.add_argument("echo")
        # self.backup_args = parser.parse_args()
        self.backup_args = copy(backup_args)
        self.prefix = 'freezer_'
        self.tmp_files = []
        self.tmp_deleted = []
        self.tmp_modified = []
        self.tmp_path = tempfile.mkdtemp(prefix=self.prefix + 'test_')
        self.create_tmp_tree(self.tmp_path)
        print '**', self.tmp_files

    def tearDown(self):
        # shutil.rmtree(self.tmp_path)
        pass

    def test_03(self):
        '''
        Test functions that manipulate the files
        '''
        dict_1 = self.snap_tmp_tree_sha1(self.tmp_files)
        self.damage_tmp_tree(self.tmp_files)
        dict_2 = self.snap_tmp_tree_sha1(self.tmp_files)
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
            # print '**', key, 'OK'

    def test_05(self):
        '''
        Maximum level filesystem backup

        freezerc --action backup
                 --path-to-backup /var/log
                 --backup-name rsync-var-log-test-XX
                 --container var-log-test-XX
                 --max-level 6
        '''
        # self.backup_args.proxy = 'http://proxy.sdc.hp.com:8080'
        # Set arguments
        self.label_print('Test FS backup non LVM with max-level 6')
        self.assertEqual(self.backup_args.mode, 'fs')
        self.backup_args.action = 'backup'
        self.backup_args.src_file = copy(self.tmp_path)
        self.backup_args.backup_name = str(uuid.uuid4())
        self.backup_args.container = self.prefix + str(uuid.uuid4())
        self.backup_args.container_segments = self.backup_args.container + \
            '_segments'
        self.backup_args.max_backup_level = 6
        # End of arguments
        # print '****', self.backup_args.__dict__
        main.freezer_main(self.backup_args)
        main.freezer_main(self.backup_args)
        self.backup_args = swift.get_containers_list(self.backup_args)
        # print '>>>', self.backup_args.containers_list
        name_list = [item['name'] for item in self.backup_args.containers_list]
        self.assertTrue(self.backup_args.container in name_list)
        self.assertTrue(self.backup_args.container_segments in name_list)

    def test_10(self):
        '''
        Dafault level filesystem backup

        freezerc --action backup
                 --path-to-backup /var/log
                 --backup-name rsync-var-log-test-XX
                 --container var-log-test-XX
        '''
        self.label_print('Test FS backup non LVM default level')
        # self.backup_args.proxy = 'http://proxy.sdc.hp.com:8080'
        # Set arguments
        self.assertEqual(self.backup_args.mode, 'fs')
        self.backup_args.action = 'backup'
        self.backup_args.src_file = copy(self.tmp_path)
        self.backup_args.backup_name = str(uuid.uuid4())
        self.backup_args.container = self.prefix + str(uuid.uuid4())
        self.backup_args.container_segments = self.backup_args.container + \
            '_segments'
        self.assertEqual(self.backup_args.max_backup_level, False)
        # End of arguments
        # print '****', self.backup_args.__dict__
        main.freezer_main(self.backup_args)
        main.freezer_main(self.backup_args)
        self.backup_args = swift.get_containers_list(self.backup_args)
        # print '>>>', self.backup_args.containers_list
        name_list = [item['name'] for item in self.backup_args.containers_list]
        self.assertTrue(self.backup_args.container in name_list)
        self.assertTrue(self.backup_args.container_segments in name_list)

if __name__ == '__main__':
    unittest.main()
