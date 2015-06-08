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
import logging
import os
import sys
import threading
from distutils import spawn

topdir = os.path.normpath(os.path.join(os.path.abspath(sys.argv[0]),
                                       os.pardir, os.pardir))
sys.path.insert(0, topdir)

from configurations import ConfigManager
from freezer_daemon import FreezerDaemon
from scheduler_job import Job

from apscheduler.schedulers.blocking import BlockingScheduler


class FreezerScheduler:
    def __init__(self, config_manager, interval, endpoint, executable):
        self.config_manager = config_manager
        self.endpoint = endpoint
        self.freezerc_executable = executable
        self._client = None
        self.lock = threading.Lock()
        self.execution_lock = threading.Lock()
        job_defaults = {
            'coalesce': True,
            'max_instances': 1
        }
        self.scheduler = BlockingScheduler(job_defaults=job_defaults)
        if self.config_manager.use_api:
            self.scheduler.add_job(self.poll, 'interval',
                                   seconds=interval, id='api_poll')
        self.add_job = self.scheduler.add_job
        self.remove_job = self.scheduler.remove_job
        self.upload_metadata = self.config_manager.upload_metadata
        self.start_session = self.config_manager.start_session
        self.end_session = self.config_manager.end_session
        self.jobs = {}

    def start(self):
        self.config_manager.register_client()
        self.poll()
        self.scheduler.start()

    def update_job(self, job_id, job_doc):
        if self.config_manager.use_api:
            try:
                return self.config_manager.update_job(job_id, job_doc)
            except Exception as e:
                logging.error("[*] Job update error: {0}".format(e))

    def update_job_status(self, job_id, status):
        doc = {'job_schedule': {'status': status}}
        self.update_job(job_id, doc)

    def is_scheduled(self, job_id):
        return self.scheduler.get_job(job_id) is not None

    def create_job(self, job_doc):
        job = Job.create(self, self.freezerc_executable, job_doc)
        if job:
            self.jobs[job.id] = job
            logging.info("Created job {0}".format(job.id))
        return job

    def poll(self):
        work_job_doc_list = []
        try:
            work_job_doc_list = self.config_manager.get_jobs()
        except Exception as e:
            logging.error("[*] Unable to get jobs: {0}".format(e))

        work_job_id_list = []

        # create job if necessary, then let it process its events
        for job_doc in work_job_doc_list:
            job_id = job_doc['job_id']
            work_job_id_list.append(job_id)
            job = self.jobs.get(job_id, None) or self.create_job(job_doc)
            if job:
                job.process_event(job_doc)

        # request removal of any job that has been removed in the api
        for job_id, job in self.jobs.iteritems():
            if job_id not in work_job_id_list:
                job.remove()

        remove_list = [job_id for job_id, job in self.jobs.items()
                       if job.can_be_removed()]

        for k in remove_list:
            self.jobs.pop(k)

    def stop(self):
        try:
            self.scheduler.shutdown(wait=False)
        except:
            pass

    def reload(self):
        logging.warning("reload not supported")


def get_args(choices):
    arg_parser = argparse.ArgumentParser()
    arg_parser.add_argument(
        'action', action='store', default=None, nargs='?',
        choices=choices,
        help='')
    arg_parser.add_argument(
        '-n', '--no-api', action='store_true',
        help='Prevents the scheduler from using the api service',
        dest='no_api', default=False)
    arg_parser.add_argument(
        '-t', '--test-only', action='store_true',
        help='Test the configuration files and exit',
        dest='test_only', default=False)
    arg_parser.add_argument(
        '-j', '--jobs-dir', action='store',
        help=('When using the api, the directory will be use to store'
              'the configuration files downloaded from the api. '
              'When api is not used, the scheduler loads any configuration '
              'file present in the directory.'),
        dest='jobs_dir', default='.')
    arg_parser.add_argument(
        '-i', '--interval', action='store',
        help=('Specifies the api-polling interval in seconds.'
              'Defaults to 60 seconds'),
        dest='interval', default=60)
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

    arg_parser.add_argument(
        '-l', '--log-file', action='store',
        help=('location of log file'),
        dest='log_file', default=None)
    return arg_parser.parse_args()


if __name__ == '__main__':

    possible_actions = ('client-register',
                        'config-download',
                        'config-upload',
                        'start', 'stop', 'status')
    args = get_args(possible_actions)

    config_manager = ConfigManager(client_id=args.client_id,
                                   jobs_dir=args.jobs_dir,
                                   no_api=args.no_api,
                                   endpoint=args.api_endpoint)

    if args.test_only or args.action == 'config-upload':
        exit_code = config_manager.upload_jobs(test_only=args.test_only)
        sys.exit(exit_code)

    if args.action == 'config-download':
        exit_code = config_manager.download_jobs()
        sys.exit(exit_code)

    if args.action == 'client-register':
        exit_code = config_manager.register_client()
        sys.exit(exit_code)

    if args.action is None:
        print "No action"
        sys.exit(1)

    path_to_binaries = os.path.abspath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        os.pardir, os.pardir, 'bin'))
    freezerc_executable = spawn.find_executable('freezerc', path_to_binaries)

    freezer_scheduler = FreezerScheduler(config_manager=config_manager,
                                         interval=int(args.interval),
                                         endpoint=args.api_endpoint,
                                         executable=freezerc_executable)

    daemon = FreezerDaemon(scheduler=freezer_scheduler)

    if args.action == 'start':
        daemon.start(log_file=args.log_file)
    elif args.action == 'stop':
        daemon.stop()
    elif args.action == 'reload':
        daemon.reload()
    elif args.action == 'status':
        daemon.status()

    sys.exit(0)
