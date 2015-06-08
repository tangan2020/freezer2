#!/usr/bin/env python
"""
Copyright 2015 Hewlett-Packard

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

import argparse
import json
import os
import sys

from prettytable import PrettyTable

try:
    from betterprint import pprint
except:
    def pprint(doc):
        print json.dumps(doc, indent=4)

topdir = os.path.normpath(os.path.join(os.path.abspath(sys.argv[0]),
                                       os.pardir, os.pardir))
sys.path.insert(0, topdir)

from apiclient import client


class ActionManager(object):
    def __init__(self, client, args):
        self.client = client
        self.action = args.action
        self.job_id = args.job
        self.session_id = args.session
        self.fname = args.fname
        self.debug = args.debug

    def load_from_file(self, fname):
        """
        Load a json-encoded data structure from disk

        :param fname: name of the file containing the json data
        :return: object data structure
        """
        with open(fname, 'rb') as fd:
            try:
                doc = json.load(fd)
            except Exception as e:
                raise Exception("Unable to load json file. {0}".format(e))
        if self.debug:
            print "File {0} loaded: ".format(fname)
        return doc

    def save_doc_to_file(self, doc, fname):
        """
        Save a data structure on disk, in json-encoded format
        :param doc: the obj to save
        :param fname: the name of the file to save to
        :return: None
        """
        with open(fname, 'w') as fd:
            json.dump(doc, fd, indent=4)
        if self.debug:
            print 'Saved doc to file: {0}'.format(fname)

    def not_implemented(self):
        print "Not yet implemented"

    def execute(self):
        self.not_implemented()


class SessionManager(ActionManager):
    def __init__(self, client, args):
        super(SessionManager, self).__init__(client, args)
        # TODO: check args
        actions = {'session-list': self.session_list,
                   'session-create': self.execute_create,
                   'session-delete': self.execute_delete,
                   'session-get': self.execute_get,
                   'session-list-job': self.execute_list_job,
                   'session-add-job': self.execute_add_job,
                   'session-remove-job': self.execute_remove_job,
                   }
        if args.action not in actions:
            raise Exception('ERROR: session action not implemented')
        self.execute = actions[args.action]

    def execute_remove_job(self):
        """
        remove the job from the session
        """
        self.client.sessions.remove_job(self.session_id, self.job_id)

    def execute_add_job(self):
        """
        adds a job to the session
        """
        self.client.sessions.add_job(self.session_id, self.job_id)

    def execute_list_job(self):
        """
        prints a list of jobs assigned to the specific session

        :return: None
        """
        session_doc = self.client.sessions.get(self.session_id)
        jobs = session_doc.get('jobs', {})
        table = PrettyTable(["job_id", "status", "result", "client_id"])
        for job_id, job_data in jobs.iteritems():
            table.add_row([job_id,
                           job_data['status'],
                           job_data['result'],
                           job_data['client_id']
                           ])
        print table

    def execute_delete(self):
        self.client.sessions.delete(self.session_id)

    def execute_create(self):
        """
        creates a session object loading it from disk

        :return: None
        """
        session_doc = self.load_from_file(self.fname)
        session_id = self.client.sessions.create(session_doc)
        print "Created job {0}".format(session_id)

    def execute_get(self):
        """
        gets a specific session object and saves it to file. If file is not
        specified the session obj is printed.
        :return: None
        """
        session_doc = self.client.sessions.get(self.session_id)
        if self.fname:
            self.save_doc_to_file(session_doc, self.fname)
        else:
            pprint(session_doc)

    def session_list(self):
        """
        print a list of all jobs

        :return: None
        """
        table = PrettyTable(["session_id", "tag", "status",
                             "description", "jobs", "last_start"])
        offset = 0
        while True:
            l = self.client.sessions.list(offset=offset)
            if not l:
                return
            offset = len(l)
            for doc in l:
                table.add_row([doc['session_id'],
                               doc['session_tag'],
                               doc['status'],
                               doc.get('description', ''),
                               len(doc.get('jobs', [])),
                               doc['last_start']])
            print table


class JobManager(ActionManager):

    def __init__(self, client, args):
        super(JobManager, self).__init__(client, args)
        # TODO: check args
        actions = {'job-list': self.execute_list,
                   'job-create': self.execute_create,
                   'job-delete': self.execute_delete,
                   'job-get': self.execute_get,
                   }
        if args.action not in actions:
            raise Exception('ERROR: job action not implemented')
        self.execute = actions[args.action]

    def execute_create(self):
        job_doc = self.load_from_file(self.fname)
        job_id = self.client.jobs.create(job_doc)
        print "Created job {0}".format(job_id)

    def execute_delete(self):
        self.client.jobs.delete(self.job_id)

    def execute_get(self):
        job_doc = self.client.jobs.get(self.job_id)
        if self.fname:
            self.save_doc_to_file(job_doc, self.fname)
        else:
            pprint(job_doc)

    def execute_list(self):
        table = PrettyTable(["job_id", "description", "actions",
                             "status", "session_id"])
        offset = 0
        search = {}    # {"match_not": [{"status": "completed"}]}
        while True:
            l = self.client.jobs.list(offset=offset, search=search)
            if not l:
                return
            offset = len(l)
            for doc in l:
                job_scheduling = doc.get('scheduling', {})
                job_status = job_scheduling.get('status', '')
                table.add_row([doc['job_id'],
                               doc.get('description', ''),
                               len(doc.get('job_actions', [])),
                               job_status,
                               doc.get('session_id', '')])
            print table


def get_args(choices):
    arg_parser = argparse.ArgumentParser()
    arg_parser.add_argument(
        'action', action='store', default=None,
        choices=choices,
        help='')
    arg_parser.add_argument(
        '--debug', action='store_true',
        help='Prints debugging output onto the console, this may include '
             'OS environment variables, request and response calls. '
             'Helpful for debugging and understanding the API calls.',
        dest='debug', default=False)
    arg_parser.add_argument(
        '-j', '--job', action='store',
        help=('name or ID of the job'),
        dest='job', default=None)
    arg_parser.add_argument(
        '-s', '--session', action='store',
        help=('name or ID of the session'),
        dest='session', default=None)
    arg_parser.add_argument(
        '--file', action='store',
        help=('Local file that contains the resource '
              'to be uploaded/downloaded'),
        dest='fname', default=None)
    arg_parser.add_argument(
        '--os-endpoint', action='store',
        help=('Specify an endpoint to use instead of retrieving '
              'one from the service catalog (via authentication). '
              'Defaults to env[OS_SERVICE_ENDPOINT]'),
        dest='os_endpoint', default=None)
    arg_parser.add_argument(
        '--os-username', action='store',
        help=('Name used for authentication with the OpenStack '
              'Identity service. Defaults to env[OS_USERNAME].'),
        dest='os_username', default=None)
    arg_parser.add_argument(
        '--os-password', action='store',
        help=('Password used for authentication with the OpenStack '
              'Identity service. Defaults to env[OS_PASSWORD].'),
        dest='os_password', default=None)
    arg_parser.add_argument(
        '--os-tenant-name', action='store',
        help=('Tenant to request authorization on. Defaults to '
              'env[OS_TENANT_NAME].'),
        dest='os_tenant_name', default=None)
    arg_parser.add_argument(
        '--os-tenant-id', action='store',
        help=('Tenant to request authorization on. Defaults to '
              'env[OS_TENANT_ID].'),
        dest='os_tenant_id', default=None)
    arg_parser.add_argument(
        '--os-auth-url', action='store',
        help=('Specify the Identity endpoint to use for '
              'authentication. Defaults to env[OS_AUTH_URL].'),
        dest='os_auth_url', default=None)
    arg_parser.add_argument(
        '--os-region-name', action='store',
        help=('Specify the region to use. Defaults to '
              'env[OS_REGION_NAME].'),
        dest='os_region_name', default=None)
    arg_parser.add_argument(
        '--os-token', action='store',
        help=('Specify an existing token to use instead of retrieving'
              ' one via authentication (e.g. with username & password). '
              'Defaults to env[OS_SERVICE_TOKEN].'),
        dest='os_token', default=None)
    arg_parser.add_argument(
        '-c', '--client-id', action='store',
        help=('Specifies the client_id used when contacting the service.'
              'If not specified it will be automatically created'
              'using the tenant-id and the machine hostname.'),
        dest='client_id', default=None)
    return arg_parser.parse_args()


class OpenstackOptions:
    def __init__(self, args, default_dict={}):
        self.username = args.os_username or\
            default_dict.get('OS_USERNAME', None)
        self.tenant_name = args.os_tenant_name or\
            default_dict.get('OS_TENANT_NAME', None)
        self.auth_url = args.os_auth_url or\
            default_dict.get('OS_AUTH_URL', None)
        self.password = args.os_password or\
            default_dict.get('OS_PASSWORD', None)
        self.tenant_id = args.os_tenant_id or\
            default_dict.get('OS_', None)
        self.region_name = args.os_region_name or\
            default_dict.get('OS_REGION_NAME', None)
        self.endpoint = args.os_endpoint or\
            default_dict.get('OS_SERVICE_ENDPOINT', None)
        if not self.valid():
            raise Exception('ERROR: OS Options not valid. {0}'.
                            format(self.reason()))

    def __str__(self):
        table = PrettyTable(["variable", "value"])
        table.add_row(['username', self.username])
        table.add_row(['tenant_name', self.tenant_name])
        table.add_row(['auth_url', self.auth_url])
        table.add_row(['password', self.password])
        table.add_row(['tenant_id', self.tenant_id])
        table.add_row(['region_name', self.region_name])
        table.add_row(['endpoint', self.endpoint])
        return table.__str__()

    def valid(self):
        if self.reason():
            return False
        return True

    def reason(self):
        return ''


if __name__ == '__main__':
    possible_actions = ('session-list',
                        'session-create',
                        'session-delete',
                        'session-get',
                        'session-list-job',
                        'session-add-job',
                        'session-remove-job',
                        'job-list',
                        'job-create',
                        'job-delete',
                        'job-get')
    args = get_args(possible_actions)
    action_manager_type = args.action.split('-', 1)[0]

    action_managers_d = {'session': SessionManager,
                         'job': JobManager}

    os_options = OpenstackOptions(args, os.environ)
    if args.debug:
        print os_options

    client = client.Client(username=os_options.username,
                           password=os_options.password,
                           tenant_name=os_options.tenant_name,
                           endpoint=os_options.endpoint,
                           auth_url=os_options.auth_url)
    if args.client_id:
        client.client_id = args.client_id

    action_manager_class = action_managers_d[action_manager_type]
    action_manager = action_manager_class(client, args)
    exit_code = action_manager.execute()
    # try:
    #     exit_code = action_manager.execute()
    # except Exception as e:
    #     print 'ERROR {0}'.format(e)
    #     exit_code = 1

    sys.exit(exit_code)
