"""Freezer restore.py related tests

(c) Copyright 2014,2015 Hewlett-Packard Development Company, L.P.
(c) Copyright 2016 Hewlett-Packard Enterprise Development Company, L.P
Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

"""

from freezer.openstack import admin
from freezer.tests import commons


class FakeBackup(object):
    def __init__(self, instance_id):
        self.id = instance_id


class TestAdmin(commons.FreezerBaseTestCase):
    def setUp(self):
        super(TestAdmin, self).setUp()
        self.backup_opt = commons.BackupOpt1()
        self.admin_os = admin.AdminOs(self.backup_opt.client_manager)
        self.client_manager = self.backup_opt.client_manager

    def test_del_off_limit_fullbackup_keep(self):
        self.admin_os.del_off_limit_fullbackup('2', 1)

    def test_del_off_limit_fullbackup_keep_two(self):
        self.admin_os.del_off_limit_fullbackup('2', 2)

    def test_remove_cinderbackup_older_than(self):
        self.admin_os.remove_cinderbackup_older_than(35, 1463896546.0)
