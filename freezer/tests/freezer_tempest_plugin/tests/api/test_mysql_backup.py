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
import os
import shutil

import datetime
import subprocess

from freezer.tests.freezer_tempest_plugin.tests.api import base
from tempest import test


class TestFreezerMysqlBackup(base.BaseFreezerTest):
    def __init__(self, *args, **kwargs):
        super(TestFreezerMysqlBackup, self).__init__(*args, **kwargs)

    def setUp(self):
        super(TestFreezerMysqlBackup, self).setUp()

        now_in_secs = datetime.datetime.now().strftime("%s")

        self.freezer_mysql_conf_file_path = ('/tmp/.freezer/db.conf/' +
                                             now_in_secs)

        self.freezer_mysql_conf_file_name = (
            self.freezer_mysql_conf_file_path + "/" + "mysql_db_conf")

        shutil.rmtree(self.freezer_mysql_conf_file_path, True)
        os.makedirs(self.freezer_mysql_conf_file_path)

        with open(self.freezer_mysql_conf_file_name, "w") as mysql_db_conf:
            mysql_db_conf.write('host=localhost\n')
            mysql_db_conf.write('user=root\n')
            mysql_db_conf.write('password=secretmysql\n')

        self.restore_target_dir = (
            "/tmp/freezer-test-backup-restore/"
            + now_in_secs)

        self.freezer_mysql_src_vol = '/dev/mysqlvg/mysqlvol'
        self.freezer_lv_dirmount = '/var/snapshot-backup'
        self.freezer_lvm_volgroup = 'mysqlvg'
        self.freezer_path_to_backup = '/var/snapshot-backup'

        self.freezer_container_name = 'freezer-test-container-mysql-0'
        self.freezer_backup_name = 'freezer-test-backup-mysql-0'

        self.freezer_mysql_conf_file = '/tmp/.freezer/freezer-mysql.conf'

        shutil.rmtree(self.restore_target_dir, True)
        os.makedirs(self.restore_target_dir)

        self.environ = super(TestFreezerMysqlBackup, self).get_environ()

    def tearDown(self):
        super(TestFreezerMysqlBackup, self).tearDown()

        shutil.rmtree(self.freezer_mysql_conf_file_name, True)

    @test.attr(type="gate")
    def test_freezer_mysql_backup(self):
        backup_args = ['freezer-agent',
                       '--lvm-srcvol',
                       self.freezer_mysql_src_vol,
                       '--lvm-dirmount',
                       self.freezer_lv_dirmount,
                       '--lvm-volgroup',
                       self.freezer_lvm_volgroup,
                       '--path-to-backup',
                       self.freezer_path_to_backup,
                       '--mysql-conf',
                       self.freezer_mysql_conf_file_name,
                       '--container',
                       self.freezer_container_name,
                       '--backup-name',
                       self.freezer_backup_name]

        backup_rc = subprocess.call(backup_args,
                                    stderr=subprocess.STDOUT,
                                    env=self.environ, shell=False)

        self.assertEqual(0, backup_rc, "Test mysql backup to swift and "
                                       "restore")
