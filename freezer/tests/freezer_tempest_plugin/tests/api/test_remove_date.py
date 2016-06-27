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
from datetime import datetime, timedelta

from tempest import test

from freezer.tests.freezer_tempest_plugin.tests.api import base
from freezer.tests.integration.common import Temp_Tree


def iso_days_ago_trimmed(days):
    """Get an ISO formatted date string for `days` days ago

    This returns the date `days` prior to the current system time in a format
    suitable for freezer-agent's `--remove-before-date`. That is, with fractional
    seconds removed from the end.

    :param days: the number of days prior to the current system time
    :return: an ISO-formatted date string with no fractional seconds
    """
    date = datetime.now() - timedelta(days=days)
    iso = date.isoformat()
    return iso.split('.')[0]


class TestFreezerRemoveDate(base.BaseFreezerTest):
    def __init__(self, *args, **kwargs):
        super(TestFreezerRemoveDate, self).__init__(*args, **kwargs)

    # noinspection PyAttributeOutsideInit
    def setUp(self):
        super(TestFreezerRemoveDate, self).setUp()

        self.environ = super(TestFreezerRemoveDate, self).get_environ()
        self.backup_name = 'backup_remove_test'

    @test.attr(type="gate")
    def test_freezer_remove_before_date_no_incremental(self):
        should_remove = [
            self.create_mutated_backup(incremental=False, days_old=60)
        ]

        should_remain = [
            self.create_mutated_backup(incremental=False, days_old=14),
            self.create_mutated_backup(incremental=False, days_old=7),
            self.create_mutated_backup(incremental=False, days_old=1)
        ]

        self.run_subprocess([
            'freezer-agent',
            '--action', 'admin',
            '--container', self.storage.path,
            '--remove-before-date', iso_days_ago_trimmed(30),
            '--storage', 'local',
            '--backup-name', self.backup_name,
        ], 'Remove backups older than 30 days')

        for i, metadata in enumerate(should_remain):
            parent, files = base.resolve_paths(metadata)
            self.assertIsNotNone(parent,
                                 'Backup with timestamp {} (#{}) should still '
                                 'exist'.format(metadata['time_stamp'], i))

        for i, metadata in enumerate(should_remove):
            parent, files = base.resolve_paths(metadata)
            self.assertIsNone(parent,
                              'Backup with timestamp {} (#{}) should be '
                              'removed'.format(metadata['time_stamp'], i))

    @test.attr(type="gate")
    def test_freezer_remove_before_date_incremental(self):
        # for incremental backups, backups older than the requested removal
        # date should not be removed if they are referenced by backups that
        # will remain
        # note: order of backup dates is important here (i.e. oldest first)
        # all subsequent backups are put in the data directory of the first
        # chronological backup, so we should make sure to produce a realistic
        # directory structure
        should_remain = [
            self.create_mutated_backup(incremental=True, days_old=60),
            self.create_mutated_backup(incremental=True, days_old=14),
            self.create_mutated_backup(incremental=True, days_old=7),
            self.create_mutated_backup(incremental=True, days_old=1)
        ]

        self.run_subprocess([
            'freezer-agent',
            '--action', 'admin',
            '--container', self.storage.path,
            '--remove-before-date', iso_days_ago_trimmed(30),
            '--storage', 'local',
            '--backup-name', self.backup_name,
        ], 'Remove backups older than 30 days')

        for i, metadata in enumerate(should_remain):
            parent, files = base.resolve_paths(metadata)
            self.assertIsNotNone(parent,
                                 'Backup with timestamp {} (#{}) should still '
                                 'exist'.format(metadata['time_stamp'], i))

    @test.attr(type="gate")
    def test_freezer_remove_before_date_always_level_trivial(self):
        # these backups should be removed since all backups fall before the
        # removal date
        should_remove = [
            self.create_mutated_backup(always_level=3, days_old=55),  # L0
            self.create_mutated_backup(always_level=3, days_old=50),  # L1
            self.create_mutated_backup(always_level=3, days_old=45),  # L2
            self.create_mutated_backup(always_level=3, days_old=40),  # L3
            self.create_mutated_backup(always_level=3, days_old=35),  # L3
        ]

        self.run_subprocess([
            'freezer-agent',
            '--action', 'admin',
            '--container', self.storage.path,
            '--remove-before-date', iso_days_ago_trimmed(30),
            '--storage', 'local',
            '--backup-name', self.backup_name,
        ], 'Remove backups older than 30 days')

        for i, metadata in enumerate(should_remove):
            parent, files = base.resolve_paths(metadata)
            self.assertIsNone(parent,
                              'Backup with timestamp {} (#{}) should be '
                              'removed'.format(metadata['time_stamp'], i))

    @test.attr(type="gate")
    def test_freezer_remove_before_date_always_level(self):
        # while L3 backups are dependent on L2...L0, they should not be
        # dependent on other L3 backups
        # other backups at the max level (L3) *should* be safely removable

        # these backups are old enough to be removed. but must stay as long as
        # dependent backups exist
        should_remain = [
            self.create_mutated_backup(always_level=3, days_old=60),  # L0
            self.create_mutated_backup(always_level=3, days_old=55),  # L1
            self.create_mutated_backup(always_level=3, days_old=50),  # L2
        ]

        # this backup falls after the removal date and could be removed safely
        # since no other backups depend on it
        should_remove = [
            # TODO(timothy.jas.buckley): disabling this check for now due to
            # bugs - freezer's internal representation of incremental backup
            # structure doesn't allow for this to be fixed
            # see also: https://bugs.launchpad.net/freezer/+bug/1596108

            # self.create_mutated_backup(always_level=3, days_old=40),  # L3
        ]

        # these backups fall after the removal date, and should always remain
        should_remain += [
            self.create_mutated_backup(always_level=3, days_old=15),  # L3
            self.create_mutated_backup(always_level=3, days_old=10),  # L3
            self.create_mutated_backup(always_level=3, days_old=5)    # L3
        ]

        self.run_subprocess([
            'freezer-agent',
            '--action', 'admin',
            '--container', self.storage.path,
            '--remove-before-date', iso_days_ago_trimmed(30),
            '--storage', 'local',
            '--backup-name', self.backup_name,
        ], 'Remove backups older than 30 days')

        for i, metadata in enumerate(should_remove):
            parent, files = base.resolve_paths(metadata)
            self.assertIsNone(parent,
                              'Backup with timestamp {} (#{}) should be '
                              'removed'.format(metadata['time_stamp'], i))

        for i, metadata in enumerate(should_remain):
            parent, files = base.resolve_paths(metadata)
            self.assertIsNotNone(parent,
                                 'Backup with timestamp {} (#{}) should '
                                 'exist'.format(metadata['time_stamp'], i))

    @test.attr(type="gate")
    def test_freezer_remove_before_date_max_level(self):
        should_remove = []
        should_remain = []

        # should be trivially removed since all backup levels fall behind the
        # removal boundary
        should_remove.extend([
            self.create_mutated_backup(max_level=3, days_old=65),
            self.create_mutated_backup(max_level=3, days_old=60),
            self.create_mutated_backup(max_level=3, days_old=55),
            self.create_mutated_backup(max_level=3, days_old=50),
        ])

        # backups with recent levels falling before the removal boundary should
        # remain, since this would otherwise break incremental backups
        should_remain.extend([
            self.create_mutated_backup(max_level=3, days_old=40),
            self.create_mutated_backup(max_level=3, days_old=35),
            self.create_mutated_backup(max_level=3, days_old=30),
            self.create_mutated_backup(max_level=3, days_old=25),
        ])

        # backups falling entirely before the removal date should always remain
        should_remain.extend([
            self.create_mutated_backup(max_level=3, days_old=20),
            self.create_mutated_backup(max_level=3, days_old=15),
            self.create_mutated_backup(max_level=3, days_old=10),
            self.create_mutated_backup(max_level=3, days_old=5)
        ])

        self.run_subprocess([
            'freezer-agent',
            '--action', 'admin',
            '--container', self.storage.path,
            '--remove-before-date', iso_days_ago_trimmed(30),
            '--storage', 'local',
            '--backup-name', self.backup_name,
        ], 'Remove backups older than 30 days')

        for i, metadata in enumerate(should_remove):
            parent, files = base.resolve_paths(metadata)
            self.assertIsNone(parent,
                              'Backup with timestamp {} (#{}) should be '
                              'removed'.format(metadata['time_stamp'], i))

        for i, metadata in enumerate(should_remain[1:]):
            parent, files = base.resolve_paths(metadata)
            self.assertIsNotNone(parent,
                                 'Backup with timestamp {} (#{}) should still '
                                 'exist'.format(metadata['time_stamp'], i))

    @test.attr(type="gate")
    def test_freezer_remove_before_date_action_backup(self):
        should_remove = []
        should_remain = []

        # full backup, L0-L3
        should_remove.extend([
            self.create_mutated_backup(max_level=3, days_old=50),
            self.create_mutated_backup(max_level=3, days_old=45),
            self.create_mutated_backup(max_level=3, days_old=40),
            self.create_mutated_backup(max_level=3, days_old=35),
        ])

        # backups L0-L2, will create L3 below
        should_remain.extend([
            self.create_mutated_backup(max_level=3, days_old=15),
            self.create_mutated_backup(max_level=3, days_old=10),
            self.create_mutated_backup(max_level=3, days_old=5),
        ])

        # create L3 in above backup
        tree = Temp_Tree()
        tree.add_random_data()
        self.source_trees.append(tree)

        self.run_subprocess([
            'freezer-agent',
            '--action', 'backup',
            '--path-to-backup', tree.path,
            '--container', self.storage.path,
            '--remove-before-date', iso_days_ago_trimmed(30),
            '--storage', 'local',
            '--backup-name', self.backup_name,
        ], 'Remove backups older than 30 days')

        for i, metadata in enumerate(should_remove):
            parent, files = base.resolve_paths(metadata)
            self.assertIsNone(parent,
                              'Backup with timestamp {} (#{}) should be '
                              'removed'.format(metadata['time_stamp'], i))

        for i, metadata in enumerate(should_remain[1:]):
            parent, files = base.resolve_paths(metadata)
            self.assertIsNotNone(parent,
                                 'Backup with timestamp {} (#{}) should still '
                                 'exist'.format(metadata['time_stamp'], i))

