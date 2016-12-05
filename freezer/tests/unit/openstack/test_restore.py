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
import json
import mock

from freezer.openstack import restore
from freezer.tests import commons


class TestRestore(commons.FreezerBaseTestCase):
    def setUp(self):
        super(TestRestore, self).setUp()

    def test_restore_cinder_by_glance(self):
        backup_opt = commons.BackupOpt1()
        restore.RestoreOs(backup_opt.client_manager, backup_opt.container,
                          backup_opt.storage)

    def test_restore_cinder_by_glance_from_local(self):
        backup_opt = commons.BackupOpt1()
        restore.RestoreOs(backup_opt.client_manager, backup_opt.container,
                          'local')

    def test_restore_cinder_with_backup_id(self):
        backup_opt = commons.BackupOpt1()
        ros = restore.RestoreOs(backup_opt.client_manager,
                                backup_opt.container, backup_opt.storage)
        ros.restore_cinder(35, 34, 33)

    def test_restore_cinder_without_backup_id(self):
        backup_opt = commons.BackupOpt1()
        ros = restore.RestoreOs(backup_opt.client_manager,
                                backup_opt.container, backup_opt.storage)
        ros.restore_cinder(35, 34)

    def test_restore_nova(self):
        backup_opt = commons.BackupOpt1()
        restore.RestoreOs(backup_opt.client_manager, backup_opt.container,
                          backup_opt.storage)

    def test_restore_nova_from_local(self):
        backup_opt = commons.BackupOpt1()
        restore.RestoreOs(backup_opt.client_manager, backup_opt.container,
                          'local')

    @mock.patch("freezer.openstack.restore.swift.SwiftStorage")
    @mock.patch("freezer.openstack.restore.RestoreOs.restore_nova")
    def test_restore_project_nova(self, mock_restore,
                                  mock_swift):
        backup_opt = commons.BackupOpt1()
        project_id = "test-project-id"
        nova_network_id = "test-nova-network-id"
        instance_ids = ["instance-id-1", "instance-id-2", "instance-id-3"]
        mock_swift_storage = mock.MagicMock()
        mock_swift.return_value = mock_swift_storage
        mock_swift_storage.client_manager = mock.MagicMock()
        mock_str = json.dumps(instance_ids)
        mock_swift_connection = mock.MagicMock()

        mock_swift_storage.client_manager.create_swift = mock.MagicMock()
        mock_swift_storage.client_manager.create_swift.return_value =\
            mock_swift_connection
        mock_body = mock.MagicMock()

        def mock_read():
            return mock_str
        mock_body.read = mock_read
        mock_swift_connection.get_object.return_value = (None, mock_body)

        restore_os = restore.RestoreOs(backup_opt.client_manager,
                                       backup_opt.container,
                                       backup_opt.storage)
        restore_os.restore_nova_tenant(project_id, None, nova_network_id,
                                       1024)
        kwargs = {"nova_network": nova_network_id}

        self.assertTrue(mock_restore.called)
        mock_restore.assert_called_with(instance_ids[-1], None,
                                        **kwargs)
