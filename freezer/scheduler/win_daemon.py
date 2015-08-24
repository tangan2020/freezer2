# Copyright 2014 Hewlett-Packard
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import json
import logging
import os
import pickle

import win32serviceutil

from freezer.utils import create_dir


class Daemon(object):

    """This Windows daemon is in charge of starting windows
    freezer service.
    """

    def __init__(self, apiclient, interval, jobs_path,
                 log_file=None):
        self.service_name = 'FreezerService'
        self.logging = self.setup_logging(log_file)
        self.apiclient = apiclient
        self.interval = interval
        self.jobs_path = jobs_path

    def start(self, log_file=None):
        """Start Freezer Service using win32 libraries and send a
        freezer-scheduler instance to the windows service.
        """
        freezer_args = {
            'apiclient': self.apiclient,
            'interval': self.interval,
            'jobs_path': self.jobs_path,
        }

        self.prepare_dir()
        self.write_pickle_temp(freezer_args, 'freezer_scheduler.dat')
        # pickle the environment to use it in the windows service
        environ = os.environ.copy()
        self.write_json_temp(environ, 'env.json')

        try:
            # start FreezerService
            win32serviceutil.StartService(self.service_name)
            logging.info('[*] freezer service started')
        except Exception as err:
            logging.error('Error starting Freezer Service: {0}'
                          .format(err))

    def stop(self):
        """Stop FreezerService using win32 libraries"""
        try:
            win32serviceutil.StopService(self.service_name)
            logging.info('[*] freezer service stopped')
        except Exception as err:
            logging.error('Error stopping Freezer Service: {0}'
                          .format(err))

    def reload(self):
        """Reload FreezerService using win32 libraries"""
        try:
            win32serviceutil.RestartService(self.service_name)
            logging.info('[*] freezer service reloaded')
        except Exception as err:
            logging.error('Error restarting Freezer Service: {0}'
                          .format(err))

    def status(self):
        """Return running status of Freezer Service
        by querying win32serviceutil.QueryServiceStatus()
        possible running status:
            1 == stop
            4 == running
        """
        if win32serviceutil.QueryServiceStatus(self.service_name)[1] == 4:
            print "{0} is running normally".format(self.service_name)
        else:
            print "{0} is *NOT* running".format(self.service_name)

    @staticmethod
    def setup_logging(log_file):
        """Configure log settings to match freezer agent and freezer scheduler
        """
        class NoLogFilter(logging.Filter):
            def filter(self, record):
                return False

        def configure_logging(file_name):
            expanded_file_name = os.path.expanduser(file_name)
            expanded_dir_name = os.path.dirname(expanded_file_name)
            create_dir(expanded_dir_name, do_log=False)
            logging.basicConfig(
                filename=expanded_file_name,
                level=logging.INFO,
                format=('%(asctime)s %(name)s %(levelname)s %(message)s'))
            # filter out some annoying messages
            # not the best position for this code
            log_filter = NoLogFilter()
            logging.getLogger("apscheduler.scheduler").\
                addFilter(log_filter)
            logging.getLogger("apscheduler.executors.default").\
                addFilter(log_filter)
            logging.getLogger("requests.packages.urllib3.connectionpool").\
                addFilter(log_filter)
            return expanded_file_name

        log_file_paths = [log_file] if log_file else [
            '~/.freezer/freezer-scheduler.log']
        for file_name in log_file_paths:
            try:
                return configure_logging(file_name)
            except IOError:
                pass

        raise Exception("Unable to write to log file")

    @staticmethod
    def write_pickle_temp(data, out_file):
        """Write pickle data to a temporary file on windows, so we can
        send a freezer-scheduler instance to FreezerService
        """
        home = 'C:\\.freezer'
        tmp_path = '{0}\\{1}'.format(home, out_file)
        try:
            with open(tmp_path, 'wb') as tmp:
                pickle.dump(data, tmp)

        except TypeError as err:
            logging.error('Error pickling data: {0}'
                          .format(err))
            raise

        return

    # not need it anymore
    @staticmethod
    def write_json_temp(data, out_file):
        """Write json data to a temporary file on windows, so we can
        send a freezer-scheduler instance to FreezerService
        """
        home = 'C:\\.freezer'
        tmp_path = '{0}\\{1}'.format(home, out_file)
        try:
            with open(tmp_path, 'wb') as tmp:
                json.dump(data, tmp)

        except TypeError as err:
            logging.error('Error saving json data: {0}'
                          .format(err))
            raise

        return

    @staticmethod
    def prepare_dir():
        """Create a .freezer folder in the root drive for windows
        to pickle freezer-scheduler object
        """
        if not os.path.isdir('C:\\.freezer'):
            os.makedirs('C:\\.freezer')
