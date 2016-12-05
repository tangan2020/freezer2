import json
import mock

from freezer.openstack.backup import BackupOs

from freezer.tests import commons


class TestBackup(commons.FreezerBaseTestCase):
    def setUp(self):
        super(TestBackup, self).setUp()

    @mock.patch("freezer.openstack.restore.swift.SwiftStorage")
    @mock.patch("freezer.openstack.backup.BackupOs.backup_nova")
    def test_backup_nova_project(self, mock_backup,
                                 mock_swift):
        backup_opt = commons.BackupOpt1()
        project_id = "test-project-id"
        instance_ids = ["instance-id-1", "instance-id-2", "instance-id-3"]
        mock_nova = mock.MagicMock()
        mock_nova.hello = "world"

        class FakeServer(object):
            def __init__(self, instance_id):
                self.id = instance_id

        def mock_list():
            return [FakeServer(instance_id) for
                    instance_id in instance_ids]

        mock_nova.servers.list = mock_list
        backup_opt.client_manager = mock.MagicMock()
        get_nova_mock = mock.MagicMock()
        get_nova_mock.return_value = mock_nova
        backup_opt.client_manager.get_nova.return_value = mock_nova
        mock_swift.return_value = mock.MagicMock()
        mock_swift_storage = mock.MagicMock()
        mock_swift.return_value = mock_swift_storage
        mock_swift_storage.client_manager = mock.MagicMock()
        instance_ids_str = json.dumps(instance_ids)
        mock_swift_connection = mock.MagicMock()

        mock_swift_connection.put_object = mock.MagicMock()
        mock_swift_storage.client_manager.create_swift = mock.MagicMock()
        mock_swift_storage.client_manager.create_swift.return_value = \
            mock_swift_connection
        backup_os = BackupOs(backup_opt.client_manager,
                             backup_opt.container, mock_swift_storage)

        backup_os.backup_nova_tenant(project_id, 1024)

        mock_swift_connection.put_object.assert_called_with(project_id,
                                                            project_id,
                                                            instance_ids_str)
        mock_backup.assert_called_with(instance_ids[-1])
