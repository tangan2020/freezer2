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
import hashlib
import json
import os
import shutil
import tempfile
import re
import time

import subprocess

from tempest import test
from tempest.lib.cli import base as cli_base
from tempest.lib.cli import output_parser

from freezer.tests.freezer_tempest_plugin.tests.api import base
from freezer.tests.integration.common import Temp_Tree

JOB_TABLE_RESULT_COLUMN = 6
JOB_TABLE_STATUS_COLUMN = 4


class BaseFreezerCliTest(base.BaseFreezerTest):
    """Base test case class for all Freezer API tests."""

    credentials = ['primary']

    @classmethod
    def setup_clients(cls):
        super(BaseFreezerCliTest, cls).setup_clients()

        cls.cli = CLIClientWithFreezer(
            username = cls.os_primary.credentials.username,
            # fails if the password contains an unescaped $ sign
            password = cls.os_primary.credentials.password.replace('$', '$$'),
            tenant_name = cls.os_primary.credentials.tenant_name,
            uri = cls.get_auth_url(),
            cli_dir = '/usr/local/bin' # devstack default
            )

    def delete_job(self, job_id):
        self.cli.freezer_scheduler(action='job-delete', flags='-c test_node -j {}'.format(job_id))

    def create_job(self, job_json):

        with tempfile.NamedTemporaryFile(delete=False) as job_file:
            job_file.write(json.dumps(job_json))
            job_file.flush()

            output = self.cli.freezer_scheduler(action='job-create', flags='-c test_node --file {}'.format(job_file.name))
            self.assertTrue(output.startswith('Created job'))
            job_id = output[len('Created job '):]

            self.addCleanup(self.delete_job, job_id)

            return job_id

    def find_job_in_job_list(self, job_id):
        job_list = output_parser.table(self.cli.freezer_scheduler(action='job-list', flags='-c test_node'))

        for row in job_list['values']:
            if row[0].strip() == job_id.strip():
                return row

        self.fail('Could not find job: {}'.format(job_id)) 

    def wait_for_job_status(self, job_id, status, timeout=360):
        start = time.time()

        while True:
            row = self.find_job_in_job_list(job_id)

            if row[JOB_TABLE_STATUS_COLUMN] == status:
                return
            elif time.time() - start > timeout:
                self.fail("Status of job '{}' is '{}'. Expected '{}'".format(job_id, row[JOB_TABLE_STATUS_COLUMN], status))
            else:
                time.sleep(1)

    def assertJobColumnEqual(self, job_id, column, expected):
        row = self.find_job_in_job_list(job_id)
        self.assertEqual(expected, row[column])



class CLIClientWithFreezer(cli_base.CLIClient):

    def freezer_scheduler(self, action, flags='', params='', fail_ok=False,
         endpoint_type='publicURL', merge_stderr=False):
        """Executes freezer-scheduler command for the given action.

        :param action: the cli command to run using freezer-scheduler
        :type action: string
        :param flags: any optional cli flags to use
        :type flags: string
        :param params: any optional positional args to use :type params: string
        :param fail_ok: if True an exception is not raised when the
                        cli return code is non-zero
        :type fail_ok: boolean
        :param endpoint_type: the type of endpoint for the service
        :type endpoint_type: string
        :param merge_stderr: if True the stderr buffer is merged into stdout
        :type merge_stderr: boolean
        """

        flags += ' --os-endpoint-type %s' % endpoint_type
        return self.cmd_with_auth(
            'freezer-scheduler', action, flags, params, fail_ok, merge_stderr)


class TestFreezerScenario(BaseFreezerCliTest):

    def setUp(self):
        super(TestFreezerScenario, self).setUp()
        self.source_tree = Temp_Tree()
        self.source_tree.add_random_data()
        self.dest_tree = Temp_Tree()

        self.cli.freezer_scheduler(action='start', flags='-c test_node')


    def tearDown(self):
        super(TestFreezerScenario, self).tearDown()
        self.source_tree.cleanup()
        self.dest_tree.cleanup()

        self.cli.freezer_scheduler(action='stop', flags='-c test_node')


    def test_simple_swift_backup(self):
        """
        This test case attempts to reproduce the following steps:

         * Create a backup job which backs up to swift
         * Wait until the backup job is complete
         * Create a restore job
         * Wait until the restore job is complete
         * Compare the original with the restored files
        """

        backup_job = {
          "job_actions": [
              {
                  "freezer_action": {
                      "action": "backup",
                      "mode": "fs",
                      "backup_name": "backup1",
                      "path_to_backup": self.source_tree.path,
                      "container": "freezer_test",
                  },
                  "max_retries": 3,
                  "max_retries_interval": 60
              }
          ],
          "description": "a test backup"
        }
        restore_job = {
          "job_actions": [
              {
                  "freezer_action": {
                      "action": "restore",
                      "restore_abs_path": self.dest_tree.path,
                      "backup_name": "backup1",
                      "container": "freezer_test",
                  },
                  "max_retries": 3,
                  "max_retries_interval": 60
              }
          ],
          "description": "a test restore"
        }

        backup_job_id = self.create_job(backup_job)
        self.wait_for_job_status(backup_job_id, 'completed')
        self.assertJobColumnEqual(backup_job_id, JOB_TABLE_RESULT_COLUMN, 'success')

        restore_job_id = self.create_job(restore_job)
        self.wait_for_job_status(restore_job_id, 'completed')
        self.assertJobColumnEqual(restore_job_id, JOB_TABLE_RESULT_COLUMN, 'success')


        self.assertTrue(self.source_tree.is_equal(self.dest_tree))



