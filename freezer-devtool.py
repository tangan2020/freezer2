#!/usr/bin/env python2


import argparse
import betterprint
import socket
import sys
from collections import OrderedDict

from freezer.utils import OpenstackOptions
import freezer.apiclient.client


global c


class SampleData:
    data = {
        "container": "my_container",
        "host_name": "myworkstation.mysite.net",
        "backup_name": "important_data",
        "timestamp": 1428509956,
        "level": 0,
        "backup_session": 1428509956,
        "max_level": 7,
        "mode" : "fs",
        "fs_real_path": "/home/mystuff",
        "vol_snap_path": "/opt/snap",
        "total_broken_links" : 5,
        "total_fs_files" : 40,
        "total_directories" : 30,
        "backup_size_uncompressed": 2000,
        "backup_size_compressed": 1000,
        "total_backup_session_size": 1000,
        "compression_alg": "gzip",
        "encrypted": True,
        "client_os": "linux",
        "broken_links": ["test1", "test2", "test3"],
        "excluded_files": ["/home/mystuff/excluded1", "/home/realstuff/excluded2"],
        "cli": "freezer action=backup ...",
        "version": "1.0"
    }

    client_0 = {
      "client_id": "fabtentant_oste",
      "description": "my freezer client 0",
      "config_id": "",
    }

    freezer_action_0 = {
        "action": "backup",
        "path_to_backup": "~/temp/dati_fondamentali",
        "container": "mio_costoso_archivio",
        "backup_name": "copia_dati_fondamentali",
        "max_level": 7,
        "dry_run": True
    }

    freezer_action_1 = {
        "action": "backup",
        "path_to_backup": "~/temp/dati_fondamentali",
        "container": "mio_costoso_archivio",
        "backup_name": "copia_dati_fondamentali",
        "max_level": 7,
        "dry_run": True
    }

    freezer_action_2 = {
        "action": "restore",
        "restore_abs_path": "~/temp/dati_fondamentali",
        "container": "mio_costoso_archivio",
        "backup_name": "copia_dati_fondamentali",
        "dry_run": True
    }

    job_action_0 = {
        "freezer_action": freezer_action_0,
        "max_retries": 3,
        "max_retries_interval": 60,
        "mandatory": True
    }

    job_action_1 = {
        "freezer_action": freezer_action_1,
        "mandatory": False
    }

    job_action_2 = {
        "freezer_action": freezer_action_2,
        "max_retries": 3,
        "max_retries_interval": 60,
        "mandatory": False
    }

    job_0 = {
        "job_actions": [job_action_0, job_action_1, job_action_2],
        "description": "one shot job",
        "job_schedule": {
            "schedule_day_of_week": "tue,wed,thu,fri,sat",
            "schedule_hour": "3",
            "schedule_minute": "15",
            "session_id": "qwerty12345qwerty12345",
            "session_tag": 0
        }
    }

    job_1 = {
        "job_actions": [job_action_0],
        "job_schedule": {
            "schedule_period": "1 week",
            "schedule_start_date": "2015-06-02T16:20:00"
        },
        "description": "recurring job"
    }

class Menu(object):
    # menu entry:
    # 'selection': ('menu text' , func, parameters)
    def __init__(self, title=''):
        self.title = title
        self.message = ''
        self.menu = OrderedDict()
        self.add_menu_entry('q', ('QUIT', 'QUIT'))
        self.add_menu_entry('z', ('BACK', 'BACK'))

    def add_submenu(self, selection, menu):
        self.menu[selection] = (menu.title, menu.run)

    def add_menu_entry(self, selection, entry):
        self.menu[selection] = entry

    def print_menu(self):
        options = self.menu.keys()
        print "----------------------"
        print "--- {0:^14} ---".format(self.title)
        print "----------------------"
        if self.message:
            print self.message
            print "----------------------"
        for selection in options:
            print "[{0}] - {1}".format(selection, self.menu[selection][0])

    def get_selection(self):
        selection = raw_input("Please Select:  ")
        try:
            func = self.menu[selection][1]
        except:
            print 'selection not valid'
            return None, None
        try:
            param = self.menu[selection][2]
        except:
            param = None
        return func, param

    def run(self):
        while True:
            self.print_menu()
            func, param = self.get_selection()
            if func == 'QUIT':
                sys.exit(0)
            if func == 'BACK':
                break
            if func:
                try:
                    func(param) if param is not None else func()
                except Exception as e:
                    print e


class BackupMenu(Menu):
    def __init__(self, title):
        super(BackupMenu, self).__init__(title)


class ClientMenu(Menu):
    def __init__(self, title):
        super(ClientMenu, self).__init__(title)
        self.client_id = c.client_id
        self.message = 'current client_id: {0}'.format(self.client_id)
        self.add_menu_entry('r', ('register my client_id', self.register))
        self.add_menu_entry('l', ('list client entries', self.list_clients))
        self.add_menu_entry('p', ('print current client', self.print_client))
        self.add_menu_entry('x', ('delete current client_id', self.delete_client))
        self.add_menu_entry('X', ('delete all client_id entries', self.delete_all))

    def print_client(self, client_id=None):
        client_id = client_id or self.client_id
        betterprint.pprint(c.registration.get(client_id))

    def delete_client(self, client_id=None):
        client_id = client_id or self.client_id
        print c.registration.delete(client_id)

    def register(self, client_id=None):
        client_id = client_id or self.client_id
        client_info = {
            "client_id": client_id,
            "hostname": socket.gethostname(),
            "description": "my simple freezer client description",
        }
        c.registration.create(client_info)

    def delete_all(self):
        while True:
            l = c.registration.list()
            if not l:
                return
            for client in l:
                client_id = client['client']['client_id']
                print 'removing client {0}'.format(client_id)
                c.registration.delete(client_id)

    def list_clients(self):
        offset = 0
        while True:
            l = c.registration.list(offset=offset)
            if not l:
                return
            offset = len(l)
            for client in l:
                betterprint.pprint(client)


class ActionMenu(Menu):
    def __init__(self, title=''):
        super(ActionMenu, self).__init__(title)
        self.add_menu_entry('l', ('list actions', self.list_actions))
        self.add_menu_entry('n', ('create some actions', self.create_actions))
        self.add_menu_entry('d', ('delete all actions', self.delete_actions))

    @staticmethod
    def list_actions():
        offset = 0
        while True:
            l = c.actions.list(offset=offset)
            if not l:
                return
            offset = len(l)
            for action in l:
                betterprint.pprint(action)

    @staticmethod
    def create_actions():
        for a in [SampleData.job_action_0,
                  SampleData.job_action_1,
                  SampleData.job_action_2]:
            print c.actions.create(a)

    @staticmethod
    def delete_actions():
        while True:
            actions = c.actions.list()
            if not actions:
                return
            for action in actions:
                action_id = action['action_id']
                print "removing action {0}".format(action_id)
                c.actions.delete(action_id)

class JobMenu(Menu):
    def __init__(self, title=''):
        super(JobMenu, self).__init__(title)
        self.add_menu_entry('a', ('list my active jobs', self.list_my_active_jobs))
        self.add_menu_entry('l', ('list my jobs', self.list_my_jobs))
        self.add_menu_entry('d', ('list ALL jobs', self.list_all_jobs))
        self.add_menu_entry('p', ('print current job', self.print_job))
        self.add_menu_entry('f', ('select first active job', self.select_first_job))
        self.add_menu_entry('x', ('delete current job', self.delete_job))
        self.add_menu_entry('X', ('delete all jobs', self.delete_all_jobs))
        self.add_menu_entry('n', ('create example job 0', self.create_example_job))
        self.add_menu_entry('X', ('delete all jobs', self.delete_all_jobs))
        self.add_menu_entry('1', ('START current job', self.set_job_event, 'start'))
        self.add_menu_entry('2', ('STOP  current job', self.set_job_event, 'stop'))
        self.add_menu_entry('3', ('ABORT current job', self.set_job_event, 'abort'))
        self.add_menu_entry('4', ('NULL  current job', self.set_job_event, 'abort'))
        self.example_job_list = [SampleData.job_0]
        self.current_job_id = None

    @staticmethod
    def _list_jobs(list_func):
        offset = 0
        while True:
            l = list_func(offset=offset)
            if not l:
                return
            offset = len(l)
            for doc in l:
                betterprint.pprint(doc)

    @staticmethod
    def list_my_jobs():
        JobMenu._list_jobs(c.jobs.list)

    @staticmethod
    def list_all_jobs():
        JobMenu._list_jobs(c.jobs.list_all)

    @staticmethod
    def list_my_active_jobs():
        search = {"match_not": [{"status": "completed"}]}
        betterprint.pprint(c.jobs.list(search=search))

    def print_job(self, job_id=None):
        job_id = job_id or self.current_job_id
        betterprint.pprint(c.jobs.get(job_id))

    def delete_job(self, job_id=None):
        job_id = job_id or self.current_job_id
        print c.jobs.delete(job_id)

    def create_example_job(self, val=0):
        print c.jobs.create(self.example_job_list[val])

    def select_first_job(self):
        search = {"match_not": [{"status": "completed"}]}
        job_list = c.jobs.list(offset=0, limit=1, search=search)
        if len(job_list) > 0:
            self.current_job_id = job_list[0]['job_id']
            print "current job = ", self.current_job_id
            self.message = 'current job_id: {0}'.format(self.current_job_id)
        else:
            print "Job list is empty"

    def delete_all_jobs(self):
        while True:
            jobs = c.jobs.list()
            if not jobs:
                return
            for job in jobs:
                job_id = job['job_id']
                print "removing job {0}".format(job_id)
                c.jobs.delete(job_id)

    def set_job_event(self, new_event, job_id=None):
        job_id = job_id or self.current_job_id
        print "changing event of job {0} to '{1}'".format(job_id, new_event)
        ver = c.jobs.update(job_id, {'job_schedule': {'event': new_event}})
        betterprint.pprint(c.jobs.get(job_id))
        print "----- UPDATED -----"
        print "UPDATED - new version: {0}".format(ver)


def get_client(environ, endpoint=None, client_id=None):
    os_options = OpenstackOptions.create_from_dict(environ)
    client = freezer.apiclient.client.Client(
        username=os_options.user_name,
        password=os_options.password,
        tenant_name=os_options.tenant_name,
        endpoint=endpoint,
        auth_url=os_options.auth_url)
    if client_id:
        client.client_id = client_id
    return client


def get_args():
    arg_parser = argparse.ArgumentParser()
    arg_parser.add_argument(
        '-a', '--api-endpoint', action='store',
        help=('Specifies the api endpoint.'
              'If not specified the scheduler retrieves the'
              'freezer api service endpoint from Keystone'),
        dest='api_endpoint', default=None)
    arg_parser.add_argument(
        '-c', '--client_id', action='store',
        help=('Specifies the client_id used when contacting the api.'
              'If not specified it will be automatically created'
              'using the tenant id and the machine hostname.'),
        dest='client_id', default=None)
    return arg_parser.parse_args()


if __name__ == '__main__':
    args = get_args()

    # ---- CONFIGURE ----
    env = {
        'OS_USERNAME': 'fabuser',
        'OS_TENANT_NAME': 'fabtenant',
        'OS_AUTH_URL':'http://192.168.20.2:5000/v2.0/',
        'OS_PASSWORD':'quiet'
    }
    endpoint = args.api_endpoint or 'http://localhost:9090'  # 'http://192.168.20.2:9090'
    client_id = args.client_id

    c = get_client(env, endpoint=endpoint, client_id=client_id)

    menu = Menu('MAIN MENU')
    backup_menu = BackupMenu('BACKUP MENU')
    client_menu = ClientMenu('CLIENT MENU')
    job_menu = JobMenu('JOB MENU')
    action_menu = ActionMenu('ACTION MENU')

    menu.add_submenu('b', backup_menu)
    menu.add_submenu('c', client_menu)
    menu.add_submenu('j', job_menu)
    menu.add_submenu('a', action_menu)
    menu.run()
    sys.exit(0)
