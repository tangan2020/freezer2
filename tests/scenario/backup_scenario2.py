#!/usr/bin/env python

from freezer import arguments, main, backup, swift
import swiftclient
import multiprocessing
import subprocess
import time
import os
import re
import random
import uuid
import unittest
import pymysql as MySQLdb
import pymongo
import argparse
from copy import copy


class TestBackupScenario1(unittest.TestCase):

    def setUp(self):
        backup_args, parser = arguments.backup_arguments()
        #print 3*'>', backup_args.__dict__
        #parser.add_argument("echo")
        #self.backup_args = parser.parse_args()
        self.backup_args = copy(backup_args)
        self.prefix = 'freezer_'

    def test_1(self):
        '''
        Maximum level filesystem backup

        freezerc --action backup
                 --path-to-backup /var/log
                 --backup-name rsync-var-log-test-XX
                 --container var-log-test-XX
                 --max-level 6
        '''
        #self.backup_args.proxy = 'http://proxy.sdc.hp.com:8080'
        # Set arguments
        n = random.randint(1, 1000)
        self.backup_args.mode = 'fs'
        self.backup_args.action = 'backup'
        self.backup_args.src_file = '/var/log'
        self.backup_args.backup_name = str(uuid.uuid4())
        self.backup_args.container = self.prefix + str(uuid.uuid4())
        self.backup_args.container_segments = self.backup_args.container + '_segments'
        self.backup_args.max_backup_level = 6
        # End of arguments
        #print '****', self.backup_args.__dict__
        main.freezer_main(self.backup_args)
        self.backup_args = swift.get_containers_list(self.backup_args)
        #print '>>>', self.backup_args.containers_list
        name_list = [item['name'] for item in self.backup_args.containers_list]
        self.assertTrue(self.backup_args.container in name_list)
        self.assertTrue(self.backup_args.container_segments in name_list)

if __name__ == '__main__':
    unittest.main()
