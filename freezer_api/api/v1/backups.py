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

import falcon


class BackupsResource(object):
    # /v1/backups/{backup_id}

    def __init__(self, storage_driver):
        self.db = storage_driver

    def on_get(self, req, resp, backup_id):
        obj = self.db.get_backup(backup_id)
        req.context['result'] = obj
        resp.status = falcon.HTTP_200


class BackupsCollectionResource(object):
    # /v1/backups

    def __init__(self, storage_driver):
        self.db = storage_driver

    def on_get(self, req, resp):
        obj_list = self.db.get_backup_list()
        req.context['result'] = {'backups': obj_list }
        resp.status = falcon.HTTP_200

    def on_post(self, req, resp):
        try:
            doc = req.context['doc']
        except KeyError:
            raise falcon.HTTPBadRequest(
                'Missing request body')

        backup_id = self.db.add_backup(doc)

        resp.status = falcon.HTTP_201
        req.context['result'] = {'backup_id': backup_id}
