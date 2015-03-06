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

"""Some helper functions to use the freezer_ui client functionality
   from horizon.
"""

import datetime
from django.conf import settings
import random
import uuid

try:
    import simplejson as json
except ImportError:
    import json as json

import freezer.apiclient.client
import warnings

from django.template.defaultfilters import date as _date
import freezer.apiclient.client
from horizon.utils import functions as utils
from openstack_dashboard import api

from horizon.utils.memoized import memoized  # noqa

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


class Configuration(object):
    def __init__(self, data_dict):
        self.data_dict = data_dict

    @property
    def id(self):
        return self.config_id

    def __getattr__(self, attr):
        """Make data_dict fields available via class interface """
        if attr in self.data_dict:
            return self.data_dict[attr]
        elif attr in self.data_dict['config_file']:
            return self.data_dict['config_file'][attr]
        else:
            return object.__getattribute__(self, attr)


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
    def __init__(self, data_dict):
        self.data_dict = data_dict

    @property
    def id(self):
        return self.client_id

    @property
    def name(self):
        return self.client_id

    def __getattr__(self, attr):
        """Make data_dict fields available via class interface """
        if attr in self.data_dict:
            return self.data_dict[attr]
        elif attr in self.data_dict['client']:
            return self.data_dict['client'][attr]
        else:
            return object.__getattribute__(self, attr)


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


##### CONNECTION #####

@memoized
def freezerclient(request):
    return freezer.apiclient.client.Client(
        token=request.user.token.id,
        auth_url=getattr(settings, 'OPENSTACK_KEYSTONE_URL'),
        endpoint='http://127.0.0.1:9090')

##### CONNECTION #####


##### CONFIG #####

def configuration_create(request, name=None, container_name=None,
                         src_file=None, levels=None, optimize=None,
                         compression=None, encryption_password=None,
                         clients=[], start_datetime=None, repeat=None,
                         exclude=None, log_file=None, proxy=None,
                         max_priority=False):

    """ Create a new configuration file """

    data = {
        "name": name,
        "container_name": container_name,
        "src_file": src_file,
        "levels": levels,
        "optimize": optimize,
        "compression": compression,
        "encryption_password": encryption_password,
        "clients": clients,
        "start_datetime": start_datetime,
        "repeat": repeat,
        "exclude": exclude,
        "log_file": log_file,
        "proxy": proxy,
        "max_priority": max_priority
    }
    return freezerclient(request).configs.create(data)


def configuration_delete(request, obj_id):
    return freezerclient(request).configs.delete(obj_id)


def configuration_clone(request, config_id):
    config_file = freezerclient(request).configs.get(config_id)
    data = config_file[0]['config_file']
    data['name'] = '{0}_clone'.format(data['name'])
    return freezerclient(request).configs.create(data)


def configuration_get(request, config_id):
    config_file = freezerclient(request).configs.get(config_id)
    if config_file:
        return [Configuration(data) for data in config_file]
    return []


def configuration_list(request):
    configurations = freezerclient(request).configs.list()
    configurations = [Configuration(data) for data in configurations]
    return configurations


##### CONFIG #####


##### CLIENT #####

def client_list(request, offset=0, limit=20, text_match=None):
    clients = freezerclient(request).registration.list(limit=9999)
    clients = [Client(client) for client in clients]
    return clients

##### CLIENT #####

####################
# Create dummy data
####################


def _create_dummy_configs():
    configs = []
    config = BackupConfiguration('test1')
    config.add_instance('test-1874b2f9-1792-4a0b-a4aa-bf6e8214cd89')
    configs.append(config)

    config2 = BackupConfiguration('test2')
    config2.add_instance('test-1874b2f9-1792-4a0b-a4aa-bf6e8214cd99')
    configs.append(config2)
    return configs


backups = []


def _get_dummy_backups(request):
    global backups

    if not backups:
        instances, has_more = api.nova.server_list(request)
        # instances = _client(request).configs.list()
        # configurations = [Configuration(data) for data in configurations]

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
        # instances, has_more = api.nova.server_list(request)
        instances = freezerclient(request).registration.list(limit=9999)
        instances = [Client(client) for client in instances]

        for i in instances:
            for y in range(1):
                b = Restore()
                b.created = datetime.datetime.now() - datetime.timedelta(
                    days=random.randint(0, 99))
                b.restored = datetime.datetime.now() - datetime.timedelta(
                    days=random.randint(0, 99))
                b.id = uuid.uuid4()
                b.backup_id = uuid.uuid4()
                b.instance_id = i.name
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


def get_backups_list2(request, offset=None, limit=None, date_from=None,
                     date_to=None, text_match=None):
    # Example on how to call the API once its ready
    #
    # backups = _client(request).backups.list(
    #     marker='container_jonas.emea.hpqcorp.net_backup_name_1428529956_4', # id
    #     limit=21, # int
    #     date_from=54343432423, # timestamp
    #     date_to=432432432432,  # timestamp
    #     text_match='test' # string
    #     )

    backups = freezerclient(request).backups.list()


#def _client(request):
#    return freezer.apiclient.client.Client(
#        token=request.user.token.id,
#        auth_url=getattr(settings, 'OPENSTACK_KEYSTONE_URL'),
#        endpoint='http://localhost:9090')


def get_clients_list(request, offset=0, limit=20, text_match=None):
    return (freezerclient(request).registration.list(limit=9999), False)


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

    backups = freezerclient(request).backups.list()
        # limit=page_size + 1,
        # offset=offset,
        # search=search)

    if len(backups) > page_size:
        backups.pop()
        has_more = True
    else:
        has_more = False

    # Wrap data in object for easier handling
    backups = [Backup(data) for data in backups]

    return backups, has_more


def get_backup(request, backup_id):
    data = freezerclient(request).backups.get(backup_id)
    if data:
        return Backup(data[0])


def get_instances_attached_to_config2(request, config_name):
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
    c = freezerclient(request)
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
