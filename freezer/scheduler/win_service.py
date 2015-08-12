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

import pickle
from os.path import expanduser

import win32service
import win32serviceutil
import win32event

from freezer.scheduler.freezer_scheduler import FreezerScheduler


class FreezerSvc(win32serviceutil.ServiceFramework):
    """Install FreezerService as a windows Service
    """
    _svc_name_ = "FreezerService"
    _svc_display_name_ = "Freezer Service"
    _svc_description_ = "Freezer Service"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        # create an event to listen for stop requests on
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)

    def SvcDoRun(self, service_name=None, freezer_scheduler=None):
        self.log('Starting FreezerService')
        rc = None

        # core functionality
        self.main()

        # if the stop event hasn't been fired keep looping
        while rc != win32event.WAIT_OBJECT_0:
            # block for 5 seconds and listen for a stop event
            rc = win32event.WaitForSingleObject(self.hWaitStop, 5000)

    def main(self):
        """This function create an instance of the freezer scheduler to
        run within the windows service, in order to communicate with it
        we need to pickle the arguments need it for freezer-scheduler
        which are:
            apiclient instance from keystone
            interval
            jobs_path
        """
        home = expanduser("~")
        tmp_path = '{0}\\AppData\\Local\\Temp\\freezer_scheduler.dat'\
            .format(home)

        with open(tmp_path, "rb") as f:
            data = pickle.load(f)

        freezer_scheduler = FreezerScheduler(
            apiclient=data['apiclient'],
            interval=data['interval'],
            job_path=data['jobs_path'])

        freezer_scheduler.start()

    # called when we're being shut down
    def SvcStop(self):
        # tell the SCM we're shutting down
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        # fire the stop event
        win32event.SetEvent(self.hWaitStop)
        self.log('FreezerService Stopped')

    def log(self, msg):
        """Windows Services cannot log on the main logging endpoint, so we
        use servicemanager.LogInfoMsg to provide status on the service,
        it's only use for starting and stopping FreezerService
        """
        import servicemanager
        servicemanager.LogInfoMsg(str(msg))


if __name__ == '__main__':
    win32serviceutil.HandleCommandLine(FreezerSvc)
