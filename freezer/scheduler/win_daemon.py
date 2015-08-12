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


import win32service
import win32con

from freezer.utils import create_subprocess


class Daemon(object):

    """This Windows daemon is in charge of starting windows
    freezer service. It does that by calling NET START | STOP
    commands in a subprocess
    """

    # TODO: use win32service to start and stop freezer service

    def __init__(self):
        self.service_name = 'FreezerService'

    def start(self):
        """Start Freezer Service using NET START"""
        cmd_start = 'NET START {service_name}'.format(
            service_name=self.service_name
        )
        err = create_subprocess(cmd_start)[1]
        if err:
            raise Exception('{0'.format(err))

    def stop(self):
        """stop Freezer Service using NET START"""
        cmd_stop = 'NET STOP {service_name}'.format(
            service_name=self.service_name
        )
        err = create_subprocess(cmd_stop)[1]
        if err:
            raise Exception('{0'.format(err))

    def reload(self):
        """Reload Freezer Service by stoping and starting the service"""
        cmd_stop = 'NET STOP {service_name}'.format(
            service_name=self.service_name
        )
        err = create_subprocess(cmd_stop)[1]
        if err:
            raise Exception('{0'.format(err))

        cmd_start = 'NET START {service_name}'.format(
            service_name=self.service_name
        )
        err = create_subprocess(cmd_start)[1]
        if err:
            raise Exception('{0'.format(err))

    def status(self):
        """Return whether Freezer Service"""
        status = self._get_status(self.service_name)
        if status:
            print("Freezer Service is running")
        else:
            print("Freezer Service is not running")

    def _get_status(self, process_name):
        """Return running status of Freezer Service
        the result of querying win32service.EnumServicesStatus()
        is a tuple for the status, the second element correspond to
        the running status:
            1 == stop
            4 == running
        """
        resume = 0
        accessSCM = win32con.GENERIC_READ
        accessSrv = win32service.SC_MANAGER_ALL_ACCESS

        #Open Service Control Manager
        hscm = win32service.OpenSCManager(None, None, accessSCM)

        #Enumerate Service Control Manager DB
        typeFilter = win32service.SERVICE_WIN32
        stateFilter = win32service.SERVICE_STATE_ALL

        statuses = win32service.EnumServicesStatus(hscm, typeFilter, stateFilter)
        for (short_name, desc, status) in statuses:
            if short_name == process_name:
                if status[1] == 4:
                    return True
                elif status[1] == 1:
                    return False
        return False
