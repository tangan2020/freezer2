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
import os

import ddt

from freezer.openstack import restore
from freezer.tests import commons


@ddt.ddt
class TestRestore(commons.FreezerBaseTestCase):
    def setUp(self):
        super(TestRestore, self).setUp()
        self.backup_opt = commons.BackupOpt1()
        self.project_id = "test-project-id"
        self.nova_network_id = "test-nova-network-id"
        self.instance_ids = ["instance-id-1", "instance-id-2", "instance-id-3"]
        self.mock_str = json.dumps(self.instance_ids)

    def test_restore_cinder_by_glance(self):
        restore.RestoreOs(self.backup_opt.client_manager,
                          self.backup_opt.container,
                          self.backup_opt.storage)

    def test_restore_cinder_by_glance_from_local(self):
        restore.RestoreOs(self.backup_opt.client_manager,
                          self.backup_opt.container,
                          'local')

    def test_restore_cinder_with_backup_id(self):
        ros = restore.RestoreOs(self.backup_opt.client_manager,
                                self.backup_opt.container,
                                self.backup_opt.storage)
        ros.restore_cinder(35, 34, 33)

    def test_restore_cinder_without_backup_id(self):
        ros = restore.RestoreOs(self.backup_opt.client_manager,
                                self.backup_opt.container,
                                self.backup_opt.storage)
        ros.restore_cinder(35, 34)

    def test_restore_nova(self):
        restore.RestoreOs(self.backup_opt.client_manager,
                          self.backup_opt.container,
                          self.backup_opt.storage)

    def test_restore_nova_from_local(self):
        restore.RestoreOs(self.backup_opt.client_manager,
                          self.backup_opt.container,
                          'local')

    @mock.patch("freezer.openstack.restore.RestoreOs.restore_nova")
    def test_restore_project_nova_from_swift_storage(self, mock_restore):
        mock_swift_storage = mock.MagicMock()
        mock_swift_storage._type = 'swift'
        mock_swift_storage.client_manager = mock.MagicMock()
        mock_swift_connection = mock.MagicMock()

        mock_swift_storage.client_manager.create_swift = mock.MagicMock(
            return_value=mock_swift_connection)

        def mock_read():
            return self.mock_str

        mock_body = mock.MagicMock()
        mock_body.read = mock_read

        mock_swift_connection.get_object.return_value = (None, mock_body)
        restore_nova_expected_kwargs = {"nova_network": self.nova_network_id}
        restore_nova_expected_calls = [
            mock.call(inst_id, None, **restore_nova_expected_kwargs)
            for inst_id in self.instance_ids]
        restore_os = restore.RestoreOs(self.backup_opt.client_manager,
                                       self.backup_opt.container,
                                       mock_swift_storage)

        restore_os.restore_nova_tenant(self.project_id, None,
                                       self.nova_network_id, 1024)

        self.assertTrue(mock_swift_storage.client_manager.create_swift.called)
        mock_swift_connection. \
            get_object.assert_called_with(self.backup_opt.container,
                                          "instance_test-project-id",
                                          1024)
        mock_restore.assert_has_calls(restore_nova_expected_calls,
                                      any_order=True)

    @ddt.data('local', 'ssh')
    @mock.patch("freezer.openstack.restore.RestoreOs.restore_nova")
    def test_restore_project_nova_from_fslike_storage(self,
                                                      storage_type,
                                                      mock_restore):
        expected_backup_file = os.path.join(self.backup_opt.container,
                                            "instance_test-project-id")
        mock_file = mock.Mock()
        mock_file.readline = mock.Mock(return_value=self.mock_str)

        class FakeReader(object):
            def __enter__(self):
                return mock_file

            def __exit__(self, *args):
                pass

        mock_fslike_storage = mock.MagicMock()
        mock_fslike_storage._type = storage_type
        mock_fslike_storage.open = mock.Mock(return_value=FakeReader())

        restore_nova_expected_kwargs = {"nova_network": self.nova_network_id}
        restore_nova_expected_calls = [
            mock.call(inst_id, None, **restore_nova_expected_kwargs)
            for inst_id in self.instance_ids]

        restore_os = restore.RestoreOs(self.backup_opt.client_manager,
                                       self.backup_opt.container,
                                       mock_fslike_storage)

        restore_os.restore_nova_tenant(self.project_id, None,
                                       self.nova_network_id, 1024)

        mock_fslike_storage.open.assert_called_once_with(expected_backup_file,
                                                         'rb')
        mock_restore.assert_has_calls(restore_nova_expected_calls,
                                      any_order=True)
