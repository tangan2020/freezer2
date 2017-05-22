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

import testtools

# TODO(vnogin): Check do we need the following imports or not
# import tempest
# from tempest.common import compute
# from tempest.common import image
from tempest.common import waiters
from tempest import config
from tempest.lib import decorators
from tempest.scenario import manager
from tempest import test
from freezer.tests.freezer_tempest_plugin.tests.scenario import test_backups

CONF = config.CONF


class TestNovaInstance(manager.ScenarioTest):
    """Test nova backups and restore
    """

    @classmethod
    def skip_checks(cls):
        super(TestNovaInstance, cls).skip_checks()
        # Let this check to be skiped for now
        raise cls.skipException("Nova simple backup test is not available.")

    def backup(self, server):
        waiters.wait_for_server_status(self.servers_client, server['id'],
                                       'ACTIVE')

    def _create_server_then_backup_and_restore(self, boot_from_volume=False):
        keypair = self.create_keypair()

        security_group = self._create_security_group()
        security_groups = [{'name': security_group['name']}]

        server = self.create_server(
            key_name=keypair['name'],
            security_groups=security_groups,
            volume_backed=boot_from_volume)

        instance_ip = self.get_server_ip(server)
        timestamp = self.create_timestamp(instance_ip,
                                          private_key=keypair['private_key'])

        # Prevent bug #1257594 from coming back
        # Unshelve used to boot the instance with the original image, not
        # with the instance snapshot
        self.backup(server)

        timestamp2 = self.get_timestamp(instance_ip,
                                        private_key=keypair['private_key'])
        self.assertEqual(timestamp, timestamp2)

    @decorators.attr(type='slow')
    @decorators.idempotent_id('1164e700-0af0-4a4c-8792-35909a88743c')
    @testtools.skipUnless(CONF.network.public_network_id,
                          'The public_network_id option must be specified.')
    @test.services('compute', 'network', 'image')
    def test_backup_instance(self):
        self._create_server_then_backup_and_restore()

    @decorators.attr(type='slow')
    @decorators.idempotent_id('c1b6318c-b9da-490b-9c67-9339b627271f')
    @testtools.skipUnless(CONF.network.public_network_id,
                          'The public_network_id option must be specified.')
    @test.services('compute', 'volume', 'network', 'image')
    def test_backup_volume_backed_instance(self):
        self._create_server_then_backup_and_restore(boot_from_volume=True)


class TestNovaScenario1(test_backups.BaseFreezerCliTest, manager.ScenarioTest):
    def setUp(self):
        super(TestNovaScenario1, self).setUp()
        self.dest_tree = test_backups.Temp_Tree()
        self.server = ""
        self.create_instance_to_backup()

        self.cli.freezer_scheduler(action='start',
                                   flags='-c test_node '
                                         '-f /tmp/freezer_tempest_job_dir/')

    def create_instance_to_backup(self, boot_from_volume=False):
        keypair = self.create_keypair()

        security_group = self._create_security_group()
        security_groups = [{'name': security_group['name']}]

        server = self.create_server(
            key_name=keypair['name'],
            security_groups=security_groups,
            volume_backed=boot_from_volume)

        # instance_ip = self.get_server_ip(server)
        # timestamp = self.create_timestamp(instance_ip,
        #                                   private_key=keypair[
        #                                       'private_key'])
        self.server = server

        # timestamp2 = self.get_timestamp(instance_ip,
        # private_key=keypair['private_key'])

    def tearDown(self):
        super(TestNovaScenario1, self).tearDown()
        self.dest_tree.cleanup()

        self.cli.freezer_scheduler(action='stop',
                                   flags='-c test_node '
                                         '-f /tmp/freezer_tempest_job_dir/')

    @decorators.attr(type='slow')
    @decorators.idempotent_id('1164e700-0af0-4a4c-8792-35909a88743c')
    @testtools.skipUnless(CONF.network.public_network_id,
                          'The public_network_id option must be specified.')
    @test.services('compute', 'network', 'image')
    def test_instance_backup(self):
        waiters.wait_for_server_status(self.servers_client, self.server['id'],
                                       'ACTIVE')
        backup_job = {
            "client_id": "test_node",
            "job_actions": [
                {
                    "freezer_action": {
                        "action": "backup",
                        "mode": "nova",
                        "storage": "local",
                        "engine": "nova",
                        "backup_name": "instance_backup1",
                        "nova_inst_id": self.server['id'],
                        "container": "/tmp/freezer_instance_test/",
                    },
                    "max_retries": 3,
                    "max_retries_interval": 60
                }
            ],
            "description": "test nova backups"
        }
        restore_job = {
            "client_id": "test_node",
            "job_actions": [
                {
                    "freezer_action": {
                        "action": "restore",
                        "storage": "local",
                        "nova_inst_id": self.server['id'],
                        "backup_name": "instance_backup1",
                        "container": "/tmp/freezer_instance_test/",
                    },
                    "max_retries": 3,
                    "max_retries_interval": 60
                }
            ],
            "description": "test nova restore"
        }

        backup_job_id = self.create_job(backup_job)
        self.cli.freezer_client(action='job-start', params=backup_job_id)
        self.wait_for_job_status(backup_job_id)
        self.assertJobColumnEqual(backup_job_id,
                                  test_backups.JOB_TABLE_RESULT_COLUMN,
                                  'success')

        restore_job_id = self.create_job(restore_job)
        self.wait_for_job_status(restore_job_id)
        self.assertJobColumnEqual(restore_job_id,
                                  test_backups.JOB_TABLE_RESULT_COLUMN,
                                  'success')
