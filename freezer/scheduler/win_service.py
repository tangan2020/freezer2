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
import win32serviceutil
import win32event


class FreezerSvc(win32serviceutil.ServiceFramework):
    """Manage freezer-scheduler as a windows service

    start the service:
    NET START FreezerService
    stop the service:
    NET STOP FreezerService
    """
    _svc_name_ = "FreezerService"
    _svc_display_name_ = "Freezer Service"
    _svc_description_ = "Freezer Service"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self,args)
        # create an event to listen for stop requests on
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        self.freezer_subprocess = None

    # core logic of the service
    def SvcDoRun(self):
        import servicemanager

        rc = None

        log_file = 'C:\\Users\\memo\\src\\freezer-scheduler.log'
        with open(log_file, 'r+') as log:
            # if the stop event hasn't been fired keep looping
            while rc != win32event.WAIT_OBJECT_0:
                log.write('freezer-scheduler running \n')
                log.flush()
                # block for 5 seconds and listen for a stop event
                rc = win32event.WaitForSingleObject(self.hWaitStop, 5000)

    # called when we're being shut down
    def SvcStop(self):
        # tell the SCM we're shutting down
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        # fire the stop event
        win32event.SetEvent(self.hWaitStop)


if __name__ == '__main__':
    win32serviceutil.HandleCommandLine(FreezerSvc)
