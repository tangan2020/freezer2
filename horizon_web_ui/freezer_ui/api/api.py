# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#  WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#  License for the specific language governing permissions and limitations
#  under the License.

"""Some helper functions to use the freezer_ui client functionality from horizon.
"""
import datetime
from django.conf import settings
import random
import uuid
import warnings

from django.template.defaultfilters import date as _date
import freezer.apiclient.client
from horizon.utils import functions as utils
from openstack_dashboard import api

API_URL = 'http://127.0.0.1:9666/v1/'

dummy_dates = [
    datetime.datetime.now() - datetime.timedelta(days=3),
    datetime.datetime.now() - datetime.timedelta(days=13),
    None
]


class BackupConfiguration(object):
    def __init__(self, name):
        self.name = name
        self.instances = []
        self.container_name = None
        self.mode = None
        self.src_file = None

    def add_instance(self, id):
        i = Instance(id)
        i.last_backup = random.choice(dummy_dates)
        self.instances.append(i)

    def reset_instances(self):
        self.instances = []


class Instance(object):
    def __init__(self, name):
        self.name = name
        self.last_backup = None


class Backup(object):
    def __init__(self, data_dict):
        self.data_dict = data_dict

    @property
    def id(self):
        return self.backup_id

    def __getattr__(self, attr):
        """Make data_dict fields available via class interface """
        if attr in self.data_dict:
            return self.data_dict[attr]
        elif attr in self.data_dict['backup_metadata']:
            return self.data_dict['backup_metadata'][attr]
        else:
            return object.__getattribute__(self, attr)


class Client(object):
    def __init__(self, id, description):
        self.client_id = id
        self.description = description

    @property
    def id(self):
        return self.client_id


class Restore(object):
    def __init__(self):
        self.instance_id = None
        self.created = None
        self.restored = None
        self.id = None
        self.backup_name = 'Backup /home/*'


def _create_client(request):
    warnings.warn('Endpoint discovery not implemented yet. Using hard-coded: {'
                  '}'.format(API_URL))
    return freezer.apiclient.Client(token=request.user.token.id,
                                    api_endpoint=API_URL)


def create_config(request, data):
    cl = _create_client(request)
    cl.config.create(data)


####################
# Create dummy data
####################


def _create_dummy_configs():
    configs = []
    config = BackupConfiguration('test1')
    config.add_instance('test-1874b2f9-1792-4a0b-a4aa-bf6e8214cd89')
    configs.append(config)

    return configs


backups = []


def _get_dummy_backups(request):
    global backups

    if not backups:
        instances, has_more = api.nova.server_list(request)

        for i in instances:
            for y in range(5):
                b = Backup({})
                b.created = datetime.datetime.now() - datetime.timedelta(
                    days=random.randint(0, 99))
                b.id = uuid.uuid4()
                backups.append(b)

    return backups


restores = []


def _get_dummy_restores(request):
    global restores

    if not restores:
        instances, has_more = api.nova.server_list(request)

        for i in instances:
            for y in range(5):
                b = Restore()
                b.created = datetime.datetime.now() - datetime.timedelta(
                    days=random.randint(0, 99))
                b.restored = datetime.datetime.now() - datetime.timedelta(
                    days=random.randint(0, 99))
                b.id = uuid.uuid4()
                b.backup_id = uuid.uuid4()
                b.instance_id = i.id
                b.description = random.choice(["Disk failure",
                                               "Windows broke",
                                               "Filesystem error",
                                               "Someone deleted those files"])
                restores.append(b)

    return restores


############################################
# Mock functions until api-server is ready
############################################

configs = _create_dummy_configs()


def get_instance_metadata(request, instance_id):
    cl = _create_client(request)
    return cl.instance.metadata(instance_id)


def get_all_backup_configurations(request):
    global configs
    return configs


def get_backup_configuration(request, config_name):
    for c in configs:
        if config_name == c.name:
            return c

    return None


def _client(request):
    return freezer.apiclient.client.Client(
        token=request.user.token.id,
        auth_url=getattr(settings, 'OPENSTACK_KEYSTONE_URL'),
        endpoint='http://localhost:9090')


def get_clients_list(request, offset=0, limit=20, text_match=None):
    return (_client(request).registration.list(limit=9999), False)


def get_backups_list(request, offset=0, time_after=None,
                     time_before=None, text_match=None):
    page_size = utils.get_page_size(request)

    search = {}

    if time_after:
        search['time_after'] = time_after
    if time_before:
        search['time_before'] = time_before

    if text_match:
        search['match'] = [
            {
                "_all": text_match,
            }
        ]

    backups = _client(request).backups.list(
        limit=page_size + 1,
        offset=offset,
        search=search)

    if len(backups) > page_size:
        backups.pop()
        has_more = True
    else:
        has_more = False

    # Wrap data in object for easier handling
    backups = [Backup(data) for data in backups]

    return (backups, has_more)


def get_backup(request, id):
    data = _client(request).backups.get(id)

    if data:
        return Backup(data[0])
    else:
        return data


def get_instances_attached_to_config(request, config_name):
    for c in configs:
        if config_name == c.name:
            return c.instances

    return []


def update_configuration(request, original_name, config, instances):
    global configs

    for c in configs:
        if original_name == c.name:
            break

    configs.remove(c)

    save_configuration(request, config, instances)


def save_configuration(request, config, instances):
    global configs

    config.reset_instances()
    for i in instances:
        config.add_instance(i)

    configs.append(config)


def get_all_restores(request):
    restores = _get_dummy_restores(request)
    return (restores, False)


def get_restore(request, id):
    restores = _get_dummy_restores(request)

    for r in restores:
        if str(r.id) == str(id):
            return r

    return None


def add_restore_action(request,
                       backup_id,
                       destination_client_id,
                       destination_path,
                       description=None,
                       dry_run=False,
                       max_prio=False):
    c = _client(request)
    backup = c.backups.get(backup_id)[0]

    action = {
        "job": {
            "action": "restore",
            "container_name": backup['backup_metadata']['container'],
            "restore-abs-path": destination_path,
            "backup-name": backup['backup_metadata']['backup_name'],
            "restore-from-host": backup['backup_metadata']['host_name'],
            "max_cpu_priority": max_prio,
            "dry_run": dry_run
        },
        "description": description,
        "client_id": destination_client_id
    }

    c.actions.create(action)




