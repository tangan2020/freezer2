"""
Copyright 2014 Hewlett-Packard

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

This product includes cryptographic software written by Eric Young
(eay@cryptsoft.com). This product includes software written by Tim
Hudson (tjh@cryptsoft.com).
========================================================================

"""

import logging
import falcon

from freezer.common.objects import BackupMetadata


class StorageEngine(object):
    def __init__(self):
        self._map = {}

    def get_backup(self, user, tenant, backup_id):
        try:
            backup_data = self._map[(user, backup_id)]
        except:
            raise falcon.HTTPError(falcon.HTTP_404,
                                   'Database Error',
                                   'backup {0} not found'.format(backup_id))
        return backup_data

    def get_backup_list(self, user, tenant):
        backup_list = []
        for (key, backup_data) in self._map.iteritems():
            if key[0] == user:
                backup_list.append(backup_data)
        return backup_list

    def add_backup(self, user, tenant, data):
        backup_data = BackupMetadata(data)
        if not backup_data.is_valid():
            raise StorageError('Bad data format')
        backup_id = backup_data.backup_id
        if (user, backup_id) in self._map:
            raise StorageError('Cannot add: data already present')
        self._map[(user, backup_id)] = backup_data
        logging.info('adding backup data with backup_id {0}'.format(backup_id))
        return backup_id

    def delete_backup(self, user, tenant, backup_id):
        try:
            backup_data = self._map.pop((user, backup_id))
        except KeyError:
            raise falcon.HTTPError(falcon.HTTP_404,
                                   'Database Error',
                                   'backup {0} not found'.format(backup_id))
        return backup_id


class StorageError(Exception):

    @staticmethod
    def handle(ex, req, resp, params):
        description = (
            'Storage Error: {0}'
            .format(ex)
        )
        raise falcon.HTTPError(falcon.HTTP_725,
                               'Database Error',
                               description)
