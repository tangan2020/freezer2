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




class BackupsCollectionResource(object):
    # /v1/backups

    def __init__(self, storage_driver):
        self.db = storage_driver

    def on_get(self, req, resp):
        # GET /v1/backups(?limit,marker)     Lists backups
        user = req.get_header('X-User-Name')
        tenant = req.get_header('X-Tenant-Name')
        obj_list = self.db.get_backup_list(user=user, tenant=tenant)
        print '-------------------------'
        print obj_list
        print '-------------------------'
        req.context['result'] = {'backups': obj_list}

    def on_post(self, req, resp):
        # POST /v1/backups    Creates backup entry
        try:
            doc = req.context['doc']
        except KeyError:
            raise falcon.HTTPBadRequest(
                'Missing request body',
                'A valid JSON document is required.')

        #id_status = req.get_header('X-Identity-Status')
        user = req.get_header('X-User-Name')
        tenant = req.get_header('X-Tenant-Name')

        backup_id = self.db.add_backup(user=user, tenant=tenant, data=doc)
        resp.status = falcon.HTTP_201
        req.context['result'] = {'backup_id': backup_id}


class BackupsResource(object):

    def __init__(self, storage_driver):
        self.db = storage_driver

    def on_get(self, req, resp, backup_id):
        # GET /v1/backups/{backup_id}     Get backup details
        user = req.get_header('X-User-Name')
        tenant = req.get_header('X-Tenant-Name')
        obj = self.db.get_backup(user=user, tenant=tenant, backup_id=backup_id)
        if obj is None:
            resp.status = falcon.HTTP_404
            req.context['result'] = {'backup_id': backup_id}
        else:
            resp.status = falcon.HTTP_200
            req.context['result'] = obj

    def on_delete(self, req, resp, backup_ip):
        # DELETE /v1/backups/{backup_id}     Deletes the specified backup
        del_backup_id = self.db.delete_backup(
            user=user, tenant=tenant, backup_id=backup_id)
        if del_backup_id is None:
            resp.status = falcon.HTTP_404
        else:
            resp.status = falcon.HTTP_204
        req.context['result'] = {'backup_id': backup_id}

