# Copyright 2015 Hewlett-Packard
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


def prepare_dir(path):
    """Create need it directory for freezer scheduler on windows"""
    if not os.path.isdir(path):
        os.makedirs(path)


class Daemon(object):
    """Daemon interface to start a windows service with a freezer-scheduler
    instance
    """
    def __init__(self, daemonizable=None):
        self.service_name = 'FreezerService'
        self.home = r'C:\.freezer'
        # this is only need it in order to have the same interface as in linux
        self.daemonizable = daemonizable

    def start(self, log_file=None):
        prepare_dir(self.home)
        self._save_environment()
        win32serviceutil.StartService(self.service_name)

    def reload(self):
        """Reload the windows service
        """
        win32serviceutil.RestartService(self.service_name)

    def stop(self):
        """Stop the windows service
        """
        win32serviceutil.StopService(self.service_name)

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

    def _save_environment(self):
        """Read the environment from the terminal where the scheduler is
        initialized and save the environment variables to be reused within the
        windows service
        """
        env_path = os.path.join(self.home, 'env.json')
        with open(env_path, 'wb') as tmp:
            json.dump(os.environ.copy(), tmp)


class NoDaemon(object):
    """A class that share the same interface as the Daemon class but doesn't
    initialize a windows service to execute the scheduler, it runs in the
    foreground
    """
    def __init__(self, daemonizable=None):
        # this is only need it in order to have the same interface as in linux
        self.daemonizable = daemonizable

    def stop(self):
        self.daemonizable.stop()

    def status(self):
        """Need it to have the same interface as Daemon
        """
        pass

    def reload(self):
        """Need it to have the same interface as Daemon
        """
        pass

    def start(self, log_file=None):
        self.daemonizable.start()
