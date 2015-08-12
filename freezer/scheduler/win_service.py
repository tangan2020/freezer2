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


import servicemanager
import win32service
import win32serviceutil
import win32event


class PySvc(win32serviceutil.ServiceFramework):
    # you can NET START/STOP the service by the following name
    _svc_name_ = "FreezerService"
    _svc_display_name_ = "Freezer Service"
    _svc_description_ = "Freezer Service"

    def __init__(self, args):
        self.home = 'C:\\.freezer'
        self.tmp_file = '{0}\\freezer_scheduler.dat'\
            .format(self.home)
        self.instance = None

        win32serviceutil.ServiceFramework.__init__(self,args)
        # create an event to listen for stop requests on
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)

    # core logic of the service
    def SvcDoRun(self):

        rc = None

        self.main()

        # if the stop event hasn't been fired keep looping
        while rc != win32event.WAIT_OBJECT_0:
            # block for 5 seconds and listen for a stop event
            rc = win32event.WaitForSingleObject(self.hWaitStop, 5000)

    # called when we're being shut down
    def SvcStop(self):
        # tell the SCM we're shutting down
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        # stop freezer
        self.instance.stop()
        # fire the stop event
        win32event.SetEvent(self.hWaitStop)

    def main(self):
        import pickle
        from freezer.scheduler.freezer_scheduler import FreezerScheduler

        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, ''))

        servicemanager.LogInfoMsg("service started")

        data = None

        try:
            with open(self.tmp_file, "rb") as f:
                data = pickle.load(f)
        except Exception as err:
            servicemanager.LogErrorMsg("{0}".format(err.message))
            raise

        try:
            self.instance = FreezerScheduler(
                apiclient=data['apiclient'],
                interval=data['interval'],
                job_path=data['jobs_path'])
        except Exception as err:
            servicemanager.LogErrorMsg("{0}".format(err.message))
            raise

        try:
            servicemanager.LogInfoMsg("Before starting scheduler")
            # freezer_scheduler.start() will lock the win service.
            self.instance.start()
        except Exception as err:
            servicemanager.LogErrorMsg("{0}".format(err.message))
            raise

if __name__ == '__main__':
    win32serviceutil.HandleCommandLine(PySvc)