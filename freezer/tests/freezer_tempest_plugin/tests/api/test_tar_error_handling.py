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
import pipes
import shutil

import subprocess
import uuid

from freezer.tests.freezer_tempest_plugin.tests.api import base
from tempest import test


class TestFreezerTarErrorHandling(base.BaseFreezerTest):

    def __init__(self, *args, **kwargs):

        super(TestFreezerTarErrorHandling, self).__init__(*args, **kwargs)

    def setUp(self):

        super(TestFreezerTarErrorHandling, self).setUp()

        self.environ = super(TestFreezerTarErrorHandling, self).get_environ()

    def tearDown(self):
        pass

    @test.attr(type="gate")
    def test_tar_error_handling(self):

        backup_args = ['freezer-agent',
                       '--path-to-backup',
                       'dir-does-not-exist',
                       '--container',
                       'dir-does-not-exist',
                       '--backup-name',
                       'test-tar-error-handling',
                       '--storage',
                       'local']

        # backup_args = pipes.quote(' '.join(backup_args))

        proc = subprocess.Popen(backup_args,
                                stderr=subprocess.PIPE,
                                stdout=subprocess.PIPE,
                                env=self.environ, shell=False)

        out, err = proc.communicate()

        # Test should never get here because subprocess should terminate and
        # never return. If we get here, then the error handling is not
        # being invoked correctly.
        self.assertEqual(1, 0, "Test tar error handling.")

