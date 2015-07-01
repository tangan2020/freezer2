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

from collections import OrderedDict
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
    nested_dict = 'job_actions'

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


class Schedule(object):

    def __init__(self, job_id, status, result):
        self.id = job_id
        self.status = status
        self.result = result


class ActionJob(object):
    def __init__(self, job_id, action_id, action, backup_name):
        self.job_id = job_id
        self.action_id = action_id
        self.action = action
        self.backup_name = backup_name


class Session(object):
    def __init__(self, description=None, hold_off=None, jobs=None,
                 last_start=None, session_id=None, session_tag=None,
                 status=None):
        self.description = description
        self.hold_off = hold_off
        self.jobs = jobs
        self.last_start = last_start
        self.session_id = session_id
        self.session_tag = session_tag
        self.status = status


class SessionJob(object):
    def __init__(self, job_id, description=None):
        self.job_id = job_id
        self.description = description


class Jobs(object):
    def __init__(self, job_id, description, result):
        self.job_id = job_id
        self.description = description
        self.result = result


def create_dict_action(**kwargs):
    """
    Create a dict only with values that exists so we avoid send keys with
    None values
    """
    return {k: v for k, v in kwargs.items() if v}


@memoized
def _freezerclient(request):
    warnings.warn('Endpoint discovery not implemented yet. Using hard-coded: {'
                  '}'.format(settings.FREEZER_API_URL))

    return freezer.apiclient.client.Client(
        token=request.user.token.id,
        auth_url=getattr(settings, 'OPENSTACK_KEYSTONE_URL'),
        endpoint=settings.FREEZER_API_URL)


def job_create(request, description=None,
               client=None, actions=None, start_datetime=None,
               interval=None, end_datetime=None):
    """Create a new job file """

    #job_actions = []
    # for action in actions:
    #    job_actions.append(action_get(request, action))

    job_schedule = create_dict_action(start_date=start_datetime,
                                      interval=interval,
                                      end_datetime=end_datetime)

    job = OrderedDict()
    job['job_actions'] = []
    job['job_schedule'] = job_schedule
    job['description'] = description
    job['client_id'] = client
    return _freezerclient(request).jobs.create(job)


def job_edit(request, description=None,
             client=None, actions=None, start_datetime=None,
             interval=None, end_datetime=None, job_id=None):

    # job_actions = []
    # for action in actions:
    #     job_actions.append(action_get(request, action))

    job_schedule = create_dict_action(start_date=start_datetime,
                                      interval=interval,
                                      end_datetime=end_datetime)

    job = OrderedDict()
    # job['job_actions'] = job_actions
    job['job_schedule'] = job_schedule
    job['description'] = description
    job['client_id'] = client
    return _freezerclient(request).jobs.update(job_id, job)


def job_delete(request, obj_id):
    return _freezerclient(request).jobs.delete(obj_id)


def job_clone(request, job_id):
    job_file = _freezerclient(request).jobs.get(job_id)
    job_file['description'] = \
        '{0}_clone'.format(job_file['description'])
    job_file.pop('job_id', None)
    job_file.pop('_version', None)
    return _freezerclient(request).jobs.create(job_file)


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


def action_create(request, action=None, mode=None, backup_name=None,
                  mysql_conf=None, sql_server_conf=None,
                  path_to_backup=None, restore_from_host=None,
                  container=None, restore_abs_path=None,
                  restore_from_date=None, cinder_vol_id=None,
                  nova_inst_id=None,
                  get_object=None, dst_file=None, remove_older_than=None,
                  remove_from_date=None, vssadmin=None, client_os=None,
                  lvm_auto_snap=None, lvm_srcvol=None, lvm_snapname=None,
                  lvm_snapsize=None, lvm_dirmount=None, lvm_volgroup=None,
                  log_file=None, exclude=None, proxy=None, os_auth_ver=None,
                  upload_limit=None, download_limit=None, optimize=None,
                  compression=None, max_segment_size=None,
                  encryption_password=None,
                  no_incremental=None, max_level=None, always_level=None,
                  restart_always_level=None, insecure=None,
                  dereference_symlink=None,
                  dry_run=None, max_priority=None, quiet=None,
                  max_retries=None, hostname=None,
                  max_retries_interval=None, mandatory=None,
                  original_name=None):

    if action == 'restore':
        job_action = create_dict_action(action=action,
                                        backup_name=backup_name,
                                        restore_abs_path=restore_abs_path,
                                        restore_from_host=restore_from_host,
                                        restore_from_date=restore_from_date,
                                        container=container,
                                        log_file=log_file)
    else:

        job_action = create_dict_action(action=action,
                                        mode=mode,
                                        backup_name=backup_name,
                                        mysql_conf=mysql_conf,
                                        sql_server_conf=sql_server_conf,
                                        path_to_backup=path_to_backup,
                                        container=container,
                                        restore_abs_path=restore_abs_path,
                                        restore_from_host=restore_from_host,
                                        restore_from_date=restore_from_date,
                                        cinder_vol_id=cinder_vol_id,
                                        nova_inst_id=nova_inst_id,
                                        get_object=get_object,
                                        dst_file=dst_file,
                                        remove_older_than=remove_older_than,
                                        remove_from_date=remove_from_date,
                                        vssadmin=vssadmin,
                                        client_os=client_os,
                                        lvm_auto_snap=lvm_auto_snap,
                                        lvm_srcvol=lvm_srcvol,
                                        lvm_snapname=lvm_snapname,
                                        lvm_snapsize=lvm_snapsize,
                                        lvm_dirmount=lvm_dirmount,
                                        lvm_volgroup=lvm_volgroup,
                                        log_file=log_file,
                                        exclude=exclude,
                                        proxy=proxy,
                                        os_auth_ver=os_auth_ver,
                                        upload_limit=upload_limit,
                                        download_limit=download_limit,
                                        optimize=optimize,
                                        compression=compression,
                                        max_segment_size=max_segment_size,
                                        encryption_password=encryption_password,
                                        no_incremental=no_incremental,
                                        max_level=max_level,
                                        always_level=always_level,
                                        restart_always_level=restart_always_level,
                                        insecure=insecure,
                                        dereference_symlink=dereference_symlink,
                                        dry_run=dry_run,
                                        max_priority=max_priority,
                                        quiet=quiet,
                                        hostname=hostname)

    action = {}

    action['freezer_action'] = job_action,
    if max_retries:
        action['max_retries'] = max_retries
    if max_retries_interval:
        action['max_retries_interval'] = max_retries_interval
    if mandatory:
        action['mandatory'] = mandatory
    action['freezer_action'] = action['freezer_action'][0]

    action_id = _freezerclient(request).actions.create(action)
    action['action_id'] = action_id

    job = _freezerclient(request).jobs.get(original_name)
    job['job_actions'].append(action)

    return _freezerclient(request).jobs.update(original_name, job)


def action_list(request):
    actions = _freezerclient(request).actions.list()
    actions = [Action(data) for data in actions]
    return actions


def actions_in_job(request, job_id):
    job = _freezerclient(request).jobs.get(job_id)
    job_id = job['job_id']
    actions = [ActionJob(job_id,
                         action['action_id'],
                         action['freezer_action']['action'],
                         action['freezer_action']['backup_name'])
               for action in job['job_actions']]
    return actions


def action_get(request, action_id):
    action = _freezerclient(request).actions.get(action_id)
    return action


def action_update(request, job_id=None, action_id=None,
                  action=None, mode=None, backup_name=None,
                  mysql_conf=None, sql_server_conf=None,
                  path_to_backup=None, restore_from_host=None,
                  container=None, restore_abs_path=None,
                  restore_from_date=None, cinder_vol_id=None,
                  nova_inst_id=None,
                  get_object=None, dst_file=None, remove_older_than=None,
                  remove_from_date=None, vssadmin=None, client_os=None,
                  lvm_auto_snap=None, lvm_srcvol=None, lvm_snapname=None,
                  lvm_snapsize=None, lvm_dirmount=None, lvm_volgroup=None,
                  log_file=None, exclude=None, proxy=None, os_auth_ver=None,
                  upload_limit=None, download_limit=None, optimize=None,
                  compression=None, max_segment_size=None,
                  encryption_password=None,
                  no_incremental=None, max_level=None, always_level=None,
                  restart_always_level=None, insecure=None,
                  dereference_symlink=None,
                  dry_run=None, max_priority=None, quiet=None,
                  max_retries=None, hostname=None,
                  max_retries_interval=None, mandatory=None,):

    job_action = create_dict_action(action=action,
                                    mode=mode,
                                    backup_name=backup_name,
                                    mysql_conf=mysql_conf,
                                    sql_server_conf=sql_server_conf,
                                    path_to_backup=path_to_backup,
                                    container=container,
                                    restore_abs_path=restore_abs_path,
                                    restore_from_host=restore_from_host,
                                    restore_from_date=restore_from_date,
                                    cinder_vol_id=cinder_vol_id,
                                    nova_inst_id=nova_inst_id,
                                    get_object=get_object,
                                    dst_file=dst_file,
                                    remove_older_than=remove_older_than,
                                    remove_from_date=remove_from_date,
                                    vssadmin=vssadmin,
                                    client_os=client_os,
                                    lvm_auto_snap=lvm_auto_snap,
                                    lvm_srcvol=lvm_srcvol,
                                    lvm_snapname=lvm_snapname,
                                    lvm_snapsize=lvm_snapsize,
                                    lvm_dirmount=lvm_dirmount,
                                    lvm_volgroup=lvm_volgroup,
                                    log_file=log_file,
                                    exclude=exclude,
                                    proxy=proxy,
                                    os_auth_ver=os_auth_ver,
                                    upload_limit=upload_limit,
                                    download_limit=download_limit,
                                    optimize=optimize,
                                    compression=compression,
                                    max_segment_size=max_segment_size,
                                    encryption_password=encryption_password,
                                    no_incremental=no_incremental,
                                    max_level=max_level,
                                    always_level=always_level,
                                    restart_always_level=restart_always_level,
                                    insecure=insecure,
                                    dereference_symlink=dereference_symlink,
                                    dry_run=dry_run,
                                    max_priority=max_priority,
                                    quiet=quiet,
                                    hostname=hostname)

    action = {}
    action['freezer_action'] = job_action,
    action['freezer_action'] = action['freezer_action'][0]

    job = _freezerclient(request).jobs.get(job_id)
    for a in job['job_actions']:
        if a['action_id'] == action_id:
            a['freezer_action'].update(action['freezer_action'])

            '''
            if a['max_retries'] and max_retries:
                a['max_retries'] = max_retries
            if a['max_retries_interval'] and max_retries_interval:
                a['max_retries_interval'] = max_retries_interval
            if a['mandatory'] and mandatory:
                a['mandatory'] = mandatory
            '''

    return _freezerclient(request).jobs.update(job_id, job)


def action_delete(request, ids):
    action_id, job_id = ids.split('===')
    job = _freezerclient(request).jobs.get(job_id)
    for action in job['job_actions']:
        if action['action_id'] == action_id:
            job['job_actions'].remove(action)
    return _freezerclient(request).jobs.update(job_id, job)


def client_list(request):
    clients = _freezerclient(request).registration.list()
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


def session_list(request):
    sessions = _freezerclient(request).sessions.list_all()
    sessions = [Session(description=data['description'],
                        hold_off=data['hold_off'],
                        jobs=data['jobs'],
                        last_start=data['last_start'],
                        session_id=data['session_id'],
                        session_tag=data['session_tag'],
                        status=data['status'])
                for data in sessions]
    return sessions


def session_create(request, description=None, start_datetime=None,
                   interval=None, end_datetime=None):
    session = create_dict_action(description=description,
                                 start_datetime=start_datetime,
                                 interval=interval,
                                 end_datetime=end_datetime)
    return _freezerclient(request).sessions.create(session)


def session_jobs_get(request, session_id):
    session = _freezerclient(request).sessions.get(session_id)
    s = Session(description=session['description'],
                hold_off=session['hold_off'],
                jobs=session['jobs'],
                last_start=session['last_start'],
                session_id=session['session_id'],
                session_tag=session['session_tag'],
                status=session['status'])
    return
    # jobs = []
    #for job in s.jobs:
    #     jobs.append(SessionJob(job['session_id']))
    #return jobs


def job_add_to_session(request, job_id, session_id):
    return _freezerclient(request).sessions.add_job(session_id, job_id)

def job_remove_from_session(request, job_id, session_id):
    return _freezerclient(request).sessions.remove_job(session_id, job_id)
