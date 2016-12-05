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

from freezer.openstack.backup import BackupOs
from freezer.tests import commons


class FakeServer(object):
    def __init__(self, instance_id):
        self.id = instance_id


@ddt.ddt
class TestBackup(commons.FreezerBaseTestCase):

    def setUp(self):
        super(TestBackup, self).setUp()
        self.backup_opt = commons.BackupOpt1()
        self.project_id = "test-project-id"
        self.instance_ids = ["instance-id-1", "instance-id-2", "instance-id-3"]
        self.instance_ids_str = json.dumps(self.instance_ids)
        servers_list = [FakeServer(instance_id) for instance_id in
                        self.instance_ids]

        mock_nova = mock.MagicMock()
        mock_nova.hello = "world"
        mock_nova.servers.list = mock.Mock(return_value=servers_list)
        self.backup_opt.client_manager = mock.MagicMock()
        self.backup_opt.client_manager.get_nova.return_value = mock_nova

    @mock.patch("freezer.openstack.backup.BackupOs.backup_nova")
    def test_backup_nova_project_to_swift_storage(self, mock_backup):
        mock_swift_connection = mock.MagicMock()
        mock_swift_connection.put_object = mock.MagicMock()

        mock_swift_storage = mock.MagicMock()
        mock_swift_storage._type = 'swift'
        mock_swift_storage.client_manager = mock.MagicMock()
        mock_swift_storage.client_manager.create_swift = mock.MagicMock(
            return_value=mock_swift_connection)

        backup_os = BackupOs(self.backup_opt.client_manager,
                             self.backup_opt.container, mock_swift_storage)
        backup_os.backup_nova_tenant(self.project_id, 1024)

        mock_swift_storage.client_manager.create_swift.assert_called_once()
        mock_swift_connection. \
            put_object.assert_called_with(self.backup_opt.container,
                                          "instance_test-project-id",
                                          self.instance_ids_str)
        mock_backup.assert_has_calls([mock.call(inst_id)
                                      for inst_id in self.instance_ids],
                                     any_order=True)

    @ddt.data('local', 'ssh')
    @mock.patch("freezer.openstack.backup.BackupOs.backup_nova")
    def test_backup_nova_project_to_fslike_storage(self,
                                                   storage_type,
                                                   mock_backup):
        local_backup_file = os.path.join(self.backup_opt.container,
                                         "instance_test-project-id")

        mock_file = mock.Mock()
        mock_file.write = mock.Mock()

        class FakeWriter(object):
            def __enter__(self):
                return mock_file

            def __exit__(self, *args):
                pass

        mock_fslike_storage = mock.MagicMock()
        mock_fslike_storage._type = storage_type
        mock_fslike_storage.open = mock.Mock(return_value=FakeWriter())

        backup_os = BackupOs(self.backup_opt.client_manager,
                             self.backup_opt.container, mock_fslike_storage)
        backup_os.backup_nova_tenant(self.project_id, 1024)

        local_backup_file = os.path.join(self.backup_opt.container,
                                         "instance_test-project-id")
        mock_fslike_storage.open.assert_called_once_with(local_backup_file,
                                                         'wb')
        mock_file.write.assert_called_once_with(self.instance_ids_str)
        mock_backup.assert_has_calls([mock.call(inst_id)
                                      for inst_id in self.instance_ids],
                                     any_order=True)
