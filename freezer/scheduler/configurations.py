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

from ConfigParser import ConfigParser
import os
import socket
import sys

topdir = os.path.normpath(os.path.join(os.path.abspath(sys.argv[0]),
                                       os.pardir, os.pardir))
sys.path.insert(0, topdir)

from utils import OpenstackOptions
from apiclient import client


class ConfigManager(object):
    def __init__(self, client_id, jobs_dir, no_api, endpoint):
        self._provided_client_id = client_id
        self.jobs_dir = jobs_dir
        self.use_api = not no_api
        self.endpoint = endpoint
        self._client = None
        if self.use_api:
            self.get_jobs = self.get_active_jobs_from_api
        else:
            self.get_jobs = self.get_jobs_from_disk

    @property
    def client(self):
        if self._client is None:
            os_options = OpenstackOptions.create_from_dict(os.environ)
            self._client = client.Client(
                username=os_options.user_name,
                password=os_options.password,
                tenant_name=os_options.tenant_name,
                endpoint=self.endpoint,
                auth_url=os_options.auth_url)
            if self._provided_client_id:
                self._client.client_id = self._provided_client_id
        return self._client

    def upload_metadata(self, metadata_doc):
        if self.use_api:
            self.client.backups.create(metadata_doc)

    def register_client(self):
        if self.use_api:
            client_info = {
                "client_id": self.client.client_id,
                "hostname": socket.gethostname()
            }
            try:
                self.client.registration.create(client_info)
            except:
                return 1
        return 0

    def upload_jobs(self, test_only):
        if not test_only:
            for job_doc in self.get_jobs_from_disk():
                try:
                    job_id = self.client.jobs.create(job_doc)
                    print "created job {0}".format(job_id)
                except Exception as e:
                    print ("Job ERROR: {0}".format(e))
        return 0

    def download_jobs(self):
        try:
            for job_doc in self.get_active_jobs_from_api():
                self.save_job_doc_to_file(job_doc)
        except Exception as e:
            print ("ERROR: {0}".format(e))
            return 1
        return 0

    def save_job_doc_to_file(self, job_doc):
        fname = 'freezer_job_{0}.conf'.format(job_doc['job_id'])
        parser = ConfigParser()
        parser.add_section('job')
        for job_k, job_v in job_doc.items():
            if job_k == 'job_action':
                parser.add_section('job_action')
                for action_k, action_v in job_v.items():
                    parser.set('job_action', action_k, action_v)
            elif job_k == 'job_schedule':
                parser.add_section('job_schedule')
                for sched_k, sched_v in job_v.items():
                    parser.set('job_schedule', sched_k, sched_v)
            else:
                parser.set('job', job_k, job_v)
        with open(fname, 'w') as f:
            parser.write(f)
        print 'created job: {0}'.format(fname)

    def get_jobs_from_disk(self):
        job_doc_list = []
        for fname in self.find_config_files(self.jobs_dir):
            doc = self.load_job_doc_from_file(fname)
            if doc:
                job_doc_list.append(doc)
        return job_doc_list

    @staticmethod
    def find_config_files(path):
        expanded_path = os.path.expanduser(path)
        if os.path.isfile(expanded_path):
            return [expanded_path]
        else:
            file_list = []
            for fname in os.walk(expanded_path).next()[2]:
                if '.CONF' == os.path.splitext(fname)[1].upper():
                    file_list.append(fname)
            return file_list

    def load_job_doc_from_file(self, fname):
        # TODO: false,None ? see arguments, line 96
        parser = ConfigParser()
        parser.read(fname)
        job_doc = {}
        if 'job' in parser.sections():
            job_doc = dict(parser.items('job'))
        if 'job_action' in parser.sections():
            job_doc['job_action'] = dict(parser.items('job_action'))
        if 'job_schedule' in parser.sections():
            job_doc['job_schedule'] = dict(parser.items('job_schedule'))
        print "Configuration file {0} loaded".format(fname)
        return job_doc

    def get_active_jobs_from_api(self):
        # might raise
        search = {"match_not": [{"status": "completed"}]}
        job_list, offset = [], 0
        while True:
            jobs = self.client.jobs.list(
                limit=10, offset=offset, search=search)
            job_list.extend(jobs)
            if len(jobs) < 10:
                break
            offset += len(jobs)
        return job_list

    def update_job(self, job_id, job_doc):
        # might raise
        self.client.jobs.update(job_id, job_doc)
