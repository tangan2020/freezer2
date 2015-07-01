# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#  WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#  License for the specific language governing permissions and limitations
#  under the License.

import logging

from django.core.urlresolvers import reverse
from django.utils.translation import ugettext_lazy as _
from django.core.urlresolvers import reverse_lazy

from horizon import workflows

from horizon import browsers
from horizon import exceptions
import horizon_web_ui.freezer_ui.api.api as freezer_api
import horizon_web_ui.freezer_ui.sessions.browsers as project_browsers
import workflows.configure as configure_workflow


LOG = logging.getLogger(__name__)


class SessionWorkflowView(workflows.WorkflowView):
    workflow_class = configure_workflow.ConfigureSession

    def get_object(self, *args, **kwargs):
        job_id = self.kwargs['backup_name']
        try:
            return freezer_api.job_get(self.request, job_id)
        except Exception:
            redirect = reverse("horizon:freezer_ui:sessions:index")
            msg = _('Unable to retrieve details.')
            exceptions.handle(self.request, msg, redirect=redirect)

    def is_update(self):
        return 'backup_name' in self.kwargs and \
               bool(self.kwargs['backup_name'])

    def get_initial(self):
        initial = super(SessionWorkflowView, self).get_initial()
        if self.is_update():
            initial.update({'original_name': None})
            job = self.get_object()[0]
            d = job.get_dict()
            initial.update({'original_name': d.get('job_id', None)})
        return initial


class SessionsView(browsers.ResourceBrowserView):
    browser_class = project_browsers.ContainerBrowser
    template_name = "freezer_ui/sessions/browser.html"

    def get_sessions_data(self):
        sessions = []
        try:
            sessions = freezer_api.session_list(self.request)
        except Exception:
            msg = _('Unable to retrieve session list.')
            exceptions.handle(self.request, msg)
        return sessions

    def get_status_data(self):
        job = []
        try:
            if self.kwargs['job_id']:  # rename job_id to session_id
                job = freezer_api.session_jobs_get(
                    self.request, self.kwargs['job_id'])

        except Exception:
            msg = _('Unable to retrieve instances for this job.')
            exceptions.handle(self.request, msg)
        return job
