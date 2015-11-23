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

import os
import json
import sys
import servicemanager
import win32service
import win32serviceutil
import win32event

class PySvc(win32serviceutil.ServiceFramework):
    _svc_name_ = "FreezerService"
    _svc_display_name_ = "Freezer Service"
    _svc_description_ = "Freezer Service"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        # create an event to listen for stop requests on
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        self.home = r'C:\.freezer'
        self.scheduler = None

    def SvcDoRun(self):
        """Run the windows service and start the scheduler in the background
        """
        rc = None

        self.main()

        # if the stop event hasn't been fired keep looping
        while rc != win32event.WAIT_OBJECT_0:
            # block for 5 seconds and listen for a stop event
            rc = win32event.WaitForSingleObject(self.hWaitStop, 5000)

    def SvcStop(self):
        """Stop the windows serive and stop the scheduler instance
        """
        # tell the SCM we're shutting down
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        # stop freezer
        self.scheduler.stop()
        # fire the stop event
        servicemanager.LogInfoMsg("freezer-scheduler stopped")
        win32event.SetEvent(self.hWaitStop)

    def main(self):
        import freezer.apiclient.client
        from freezer.scheduler.freezer_scheduler import FreezerScheduler

        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, ''))

        self._set_environmet()

        try:
            client = freezer.apiclient.client.Client(
                version='2',
                username=os.environ['OS_USERNAME'],
                password=os.environ['OS_PASSWORD'],
                tenant_name=os.environ['OS_TENANT_NAME'],
                auth_url=os.environ['OS_AUTH_URL'],
                endpoint=os.environ['OS_BACKUP_URL'])
        except Exception as error:
            servicemanager.LogErrorMsg('Error creating client instance: {}'.
                format(error.message))
            raise

        try:
            self.scheduler = FreezerScheduler(
                apiclient=client, interval=60,
                job_path=r'C:\.freezer\scheduler\conf.d')
        except Exception as error:
            servicemanager.LogErrorMsg('Error creating scheduler instance: {}'.
                format(error.message))
            raise

        try:
            self.scheduler.start()
        except Exception as error:
            servicemanager.LogErrorMsg('Error starting scheduler: {}'.
                format(error.message))
            raise

    def _set_environmet(self):
        """Read the environment variables saved by the win_daemon and restore it
        here for the windows service
        """
        json_env = os.path.join(self.home, 'env.json')
        with open(json_env, 'rb') as fp:
            env = json.loads(fp.read())
            for k, v in env.iteritems():
                os.environ[str(k).strip()] = str(v).strip()


if __name__ == '__main__':
    if len(sys.argv) == 1:
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(PySvc)
        servicemanager.StartServiceCtrlDispatcher()
    else:
        win32serviceutil.HandleCommandLine(PySvc)
