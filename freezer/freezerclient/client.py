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

import os
import sys

possible_topdir = os.path.normpath(os.path.join(os.path.abspath(sys.argv[0]),
                                   os.pardir, os.pardir, os.pardir))
if os.path.exists(os.path.join(possible_topdir, 'freezer', '__init__.py')):
    sys.path.insert(0, possible_topdir)

import keystoneclient
from keystoneclient import session

import requests

from freezer.common.objects import BackupMetadata


class BackupsManager(object):

    def __init__(self, client):
        self.client = client
        self.endpoint = self.client.endpoint + 'backups/'
        self.headers = {'X-Auth-Token': client.token}

    def create(self, backup_metadata, username=None, tenant_name=None):
        r = requests.post(self.endpoint, data=backup_metadata.data, headers=self.headers)
        if r.status_code != 201:
            raise Exception("Error {0}".format(r.status_code))
        backup_id = r.json()['backup_id']
        return backup_id

    def delete(self, backup_id, username=None, tenant_name=None):
        # TODO:
        pass

    def list(self,  username=None, tenant_name=None):
        r = requests.get(self.endpoint, headers=self.headers)
        if r.status_code != 200:
            raise Exception("Error {0}".format(r.status_code))
        backup_d_list = r.json()['backups']
        return [BackupMetadata.un_serialize(d) for d in backup_d_list]

    def get(self, backup_id, username=None, tenant_name=None):
        endpoint = self.endpoint + backup_id
        r = requests.get(endpoint, headers=self.headers)
        if r.status_code == 404:
            return None
        backup_d = r.json()
        return BackupMetadata.un_serialize(backup_d)


class Client(object):

    def __init__(self, version='1', token=None, username=None, password=None, tenant_name=None, auth_url=None, endpoint=None, session=None):
        if endpoint is None:
                raise Exception('Missing endpoint information')
        self.endpoint = endpoint

        if token is not None:
            # validate the token ?
            self.token = token
        elif session is not None:
            assert isinstance(session, keystoneclient.session.Session)
            # TODO: handle session auth
        else:
            self.username = username
            self.tenant_name = tenant_name
            kc = keystoneclient.v2_0.client.Client(
                username=username,
                password=password,
                tenant_name=tenant_name,
                auth_url=auth_url)
            self.token = kc.auth_token
        self.backups = BackupsManager(self)


if __name__ == '__main__':
    # example usage
    my_token = '9fbade528cdc426480509a4c791d0011'
    my_endpoint = 'http://localhost:9090/v1/'

    client = Client(token=my_token, endpoint=my_endpoint)
    # or use
    # Client(username=my_user, password=my_pass, tenant_name=my_tenant, auth_url='http://keystonehost:35357/v2.0/', endpoint=api_endpoint)



    # get a list of backups
    try:
        backup_data_list = client.backups.list()
    except Exception as e:
        print "ERROR: {}".format(e)
        backup_data_list = []

    for b in backup_data_list:
        print b.data


    # get a specific backup
    b = client.backups.get('freezer_container_alpha_important_data_backup_12341234_0')
    if b is None:
        print "no result"
    else:
        print b.data


    # create an entry
    data = '{' \
           '  "container": "freezer_container",' \
           '  "host_name": "alpha",' \
           '  "backup_name": "important_data_backup",' \
           '  "timestamp": 12341266,' \
           '  "level": 3,' \
           '  "backup_session": 12341234,' \
           '  "max_level": 5,' \
           '  "mode" : "fs",' \
           '  "fs_real_path": "/blabla",' \
           '  "vol_snap_path": "/blablasnap",' \
           '  "total_broken_links" : 0,' \
           '  "total_fs_files" : 11,' \
           '  "total_directories" : 2,' \
           '  "backup_size_uncompressed" : 1212,' \
           '  "backup_size_compressed" : 1212,' \
           '  "total_backup_session_size" : 1212,' \
           '  "compression_alg": "None",' \
           '  "encrypted": "false",' \
           '  "client_os": "linux"' \
           '}'
    b = BackupMetadata(data)
    try:
        backup_id = client.backups.create(b)
        print 'data created, backup_id is {0}'.format(backup_id)
    except Exception as e:
        print "creation ERROR: {0}".format(e)
