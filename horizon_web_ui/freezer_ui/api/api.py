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

from django.conf import settings
import warnings

import freezer.apiclient.client

from horizon.utils import functions as utils
from horizon.utils.memoized import memoized  # noqa


class Dict2Object(object):
    """Makes dictionary fields accessible as if they are attributes.

    The dictionary keys become class attributes. It is possible to use one
    nested dictionary by overwriting nested_dict with the key of that nested
    dict.

    This class is needed because we mostly deal with objects in horizon (e.g.
    for providing data to the tables) but the api only gives us json data.
    """
    nested_dict = None

    def __init__(self, data_dict):
        self.data_dict = data_dict

    def __getattr__(self, attr):
        """Make data_dict fields available via class interface """
        if attr in self.data_dict:
            return self.data_dict[attr]
        elif attr in self.data_dict[self.nested_dict]:
            return self.data_dict[self.nested_dict][attr]
        else:
            return object.__getattribute__(self, attr)

    def get_dict(self):
        return self.data_dict


class Action(Dict2Object):
    nested_dict = 'job_action'

    @property
    def id(self):
        return self.job_id


class Job(Dict2Object):
    nested_dict = 'job_action'

    @property
    def id(self):
        return self.job_id


class Backup(Dict2Object):
    nested_dict = 'backup_metadata'

    @property
    def id(self):
        return self.backup_id


class Client(Dict2Object):
    nested_dict = 'client'

    @property
    def id(self):
        return self.client_id

    @property
    def name(self):
        return self.client_id


class ConfigClient(object):

    def __init__(self, name, last_backup):
        self.id = name
        self.name = name
        self.last_backup = last_backup


def create_dict_action(**kwargs):
    return {k: v for k, v in kwargs.items() if v}


@memoized
def _freezerclient(request):
    warnings.warn('Endpoint discovery not implemented yet. Using hard-coded: {'
                  '}'.format(settings.FREEZER_API_URL))

    return freezer.apiclient.client.Client(
        token=request.user.token.id,
        auth_url=getattr(settings, 'OPENSTACK_KEYSTONE_URL'),
        endpoint=settings.FREEZER_API_URL)


def job_create(request, backup_name=False, action='backup',
               container='freezer_backups', mode='fs',
               path_to_backup=False, optimize=False,
               compression=False, encryption_password=False,
               client_id=None, start_datetime=None, interval=None,
               exclude=False, log_file=None, proxy=False,
               max_priority=False, description=False,
               os='', mysql_conf=False, sql_server_conf=False,
               upload=True, vssadmin=False, lvm_auto_snap=False,
               lvm_srcvol=False, lvm_snapname=False,
               lvm_snapsize=False, lvm_dirmount=False,
               lvm_volgroup=False, get_object=False, dst_file=False,
               remove_older_than=False, restore_abs_path=False,
               restore_from_host=False, restore_from_date=False,
               insecure=False, os_auth_ver=2, dry_run=False,
               upload_limit=-1, cinder_vol_id=False, nova_inst_id=False,
               download_limit=-1, max_segment_size=67108864,
               hostname=False, no_incremental=False,
               max_level=False, always_level=False,
               restart_always_level=False,
               dereference_symlink=None, quiet=False):
    """Create a new job file """
    job_action = create_dict_action(backup_name=backup_name, action=action,
                                    container=container, mode=mode,
                                    path_to_backup=path_to_backup,
                                    optimize=optimize, compression=compression,
                                    encryption_password=encryption_password,
                                    exclude=exclude,
                                    log_file=log_file, proxy=proxy,
                                    max_priority=max_priority, os=os,
                                    mysql_conf=mysql_conf,
                                    sql_server_conf=sql_server_conf,
                                    upload=upload, vssadmin=vssadmin,
                                    lvm_auto_snap=lvm_auto_snap,
                                    lvm_srcvol=lvm_srcvol,
                                    lvm_snapname=lvm_snapname,
                                    lvm_snapsize=lvm_snapsize,
                                    lvm_dirmount=lvm_dirmount,
                                    lvm_volgroup=lvm_volgroup,
                                    get_object=get_object, dst_file=dst_file,
                                    remove_older_than=remove_older_than,
                                    restore_abs_path=restore_abs_path,
                                    restore_from_host=restore_from_host,
                                    restore_from_date=restore_from_date,
                                    insecure=insecure,
                                    os_auth_ver=os_auth_ver,
                                    dry_run=dry_run,
                                    upload_limit=upload_limit,
                                    cinder_vol_id=cinder_vol_id,
                                    nova_inst_id=nova_inst_id,
                                    download_limit=download_limit,
                                    max_segment_size=max_segment_size,
                                    hostname=hostname,
                                    no_incremental=no_incremental,
                                    max_level=max_level,
                                    always_level=always_level,
                                    restart_always_level=restart_always_level,
                                    dereference_symlink=dereference_symlink,
                                    quiet=quiet)

    job_schedule = create_dict_action(start_datetime=start_datetime,
                                      interval=interval)
    job = {
        'job_action': job_action,
        'job_schedule': job_schedule,
        'description': description,
        'client_id': client_id
    }
    return _freezerclient(request).jobs.create(job)


def job_update(request, job_id=None, backup_name=False,
               container='freezer_backups', mode='fs',
               path_to_backup=False, optimize=False,  action='backup',
               compression=False, encryption_password=False,
               client_id=None, start_datetime=False, interval=False,
               exclude=False, log_file=None, proxy=False,
               max_priority=False, description=False,
               os='', mysql_conf=False, sql_server_conf=False,
               upload=True, vssadmin=False, lvm_auto_snap=False,
               lvm_srcvol=False, lvm_snapname=False,
               lvm_snapsize=False, lvm_dirmount=False,
               lvm_volgroup=False, get_object=False, dst_file=False,
               remove_older_than=False, restore_abs_path=False,
               restore_from_host=False, restore_from_date=False,
               insecure=False, os_auth_ver=2, dry_run=False,
               upload_limit=-1, cinder_vol_id='', nova_inst_id='',
               download_limit=-1, max_segment_size=67108864,
               hostname=False, no_incremental=False,
               max_level=False, always_level=False,
               restart_always_level=False,
               dereference_symlink=None, quiet=False):

    """Update a new configuration file """
    job_action = create_dict_action(backup_name=backup_name, action=action,
                                    container=container, mode=mode,
                                    path_to_backup=path_to_backup,
                                    optimize=optimize, compression=compression,
                                    encryption_password=encryption_password,
                                    exclude=exclude,
                                    log_file=log_file, proxy=proxy,
                                    max_priority=max_priority, os=os,
                                    mysql_conf=mysql_conf,
                                    sql_server_conf=sql_server_conf,
                                    upload=upload, vssadmin=vssadmin,
                                    lvm_auto_snap=lvm_auto_snap,
                                    lvm_srcvol=lvm_srcvol,
                                    lvm_snapname=lvm_snapname,
                                    lvm_snapsize=lvm_snapsize,
                                    lvm_dirmount=lvm_dirmount,
                                    lvm_volgroup=lvm_volgroup,
                                    get_object=get_object, dst_file=dst_file,
                                    remove_older_than=remove_older_than,
                                    restore_abs_path=restore_abs_path,
                                    restore_from_host=restore_from_host,
                                    restore_from_date=restore_from_date,
                                    insecure=insecure,
                                    os_auth_ver=os_auth_ver,
                                    dry_run=dry_run,
                                    upload_limit=upload_limit,
                                    cinder_vol_id=cinder_vol_id,
                                    nova_inst_id=nova_inst_id,
                                    download_limit=download_limit,
                                    max_segment_size=max_segment_size,
                                    hostname=hostname,
                                    no_incremental=no_incremental,
                                    max_level=max_level,
                                    always_level=always_level,
                                    restart_always_level=restart_always_level,
                                    dereference_symlink=dereference_symlink,
                                    quiet=quiet)

    job_schedule = create_dict_action(start_datetime=start_datetime,
                                      interval=interval)
    job = {
        'job_action': job_action,
        'job_schedule': job_schedule,
        'description': description,
        'client_id': client_id
    }
    return _freezerclient(request).jobs.update(job_id, job)


def job_delete(request, obj_id):
    return _freezerclient(request).jobs.delete(obj_id)


def job_clone(request, job_id):
    job_file = _freezerclient(request).jobs.get(job_id)
    data = job_file
    data['job_action']['backup_name'] = \
        '{0}_clone'.format(data['job_action']['backup_name'])
    data.pop('job_id', None)
    return _freezerclient(request).jobs.create(data)


def job_get(request, job_id):
    job_file = _freezerclient(request).jobs.get(job_id)
    if job_file:
        job_item = [job_file]
        job = [Job(data) for data in job_item]
        return job
    return []


def job_list(request):
    jobs = _freezerclient(request).jobs.list_all()
    jobs = [Job(data) for data in jobs]
    return jobs


def clients_in_job(request, job_id):
    job = job_get(request, job_id)
    clients = []
    last_backup = None
    clients_dict = [c.get_dict() for c in job]
    for client in clients_dict:
        # TODO: refactor for new client approach
        pass
        '''
        for client_id in client['job_file']['clients']:
            backups, has_more = backups_list(request, text_match=client_id)
            backups = [Backup(data) for data in backups]
            backups = [b.get_dict() for b in backups]
            for backup in backups:
                last_backup = backup.data_dict['backup_metadata']['timestamp']
            clients.append(ConfigClient(client_id, last_backup))
        '''
    return clients


def client_list(request, limit=100):
    clients = _freezerclient(request).registration.list(limit=limit)
    clients = [Client(client) for client in clients]
    return clients


def backups_list(request, offset=0, time_after=None, time_before=None,
                 text_match=None):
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

    backups = _freezerclient(request).backups.list(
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

    return backups, has_more


def backup_get(request, backup_id):
    data = _freezerclient(request).backups.get(backup_id)
    if data:
        return Backup(data[0])


def restore_action_create(request,
                          backup_id,
                          destination_client_id,
                          destination_path,
                          description=None,
                          dry_run=False,
                          max_prio=False):
    c = _freezerclient(request)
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

    c.jobs.create(action)


def actions_list(request, offset=0):
    page_size = utils.get_page_size(request)

    actions = _freezerclient(request).jobs.list_all(
        limit=page_size + 1,
        offset=offset)

    if len(actions) > page_size:
        actions.pop()
        has_more = True
    else:
        has_more = False

    # Wrap data in object for easier handling
    actions = [Action(data) for data in actions]

    return actions, has_more


def overview_get(request):
    return _freezerclient(request).overview.get()
