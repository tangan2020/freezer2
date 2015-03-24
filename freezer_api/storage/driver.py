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


class StorageEngine(object):
    def __init__(self):
        self._map = {}
        self.lastkey = 0

    def generate_backup_id(self, obj):
        self.lastkey += 1
        return str(self.lastkey)

    def get_backup(self, backup_id):
        return self._map.get(backup_id, None)

    def get_backup_list(self):
        return self._map.values()

    def add_backup(self, backup_obj):
        id = self.generate_backup_id(backup_obj)
        self._map[id] = backup_obj
        logging.info('adding obj with id {0}'.format(id))
        return id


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
