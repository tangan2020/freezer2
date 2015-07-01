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
import horizon_web_ui.freezer_ui.jobs.browsers as project_browsers
import workflows.configure as configure_workflow
import workflows.action as action_workflow
import workflows.session as session_workflow


LOG = logging.getLogger(__name__)


class JobWorkflowView(workflows.WorkflowView):
    workflow_class = configure_workflow.ConfigureJob

    def get_object(self, *args, **kwargs):
        job_id = self.kwargs['backup_name']
        try:
            return freezer_api.job_get(self.request, job_id)
        except Exception:
            redirect = reverse("horizon:freezer_ui:jobs:index")
            msg = _('Unable to retrieve details.')
            exceptions.handle(self.request, msg, redirect=redirect)

    def is_update(self):
        return 'backup_name' in self.kwargs and \
               bool(self.kwargs['backup_name'])

    def get_initial(self):
        initial = super(JobWorkflowView, self).get_initial()
        if self.is_update():
            initial.update({'original_name': None})
            job = self.get_object()[0]
            d = job.get_dict()
            initial['job_id'] = d.get('job_id', None)
            initial['description'] = d.get('description', None)
            initial['client'] = d.get('client_id', None)
            initial['actions'] = d.get('job_actions', None)
            initial['schedule_start_date'] = \
                d['job_schedule'].get('schedule_start_date', None)
            initial['schedule_interval'] = \
                d['job_schedule'].get('schedule_interval', None)
            initial['schedule_end_date'] = \
                d['job_schedule'].get('schedule_end_date', None)
            initial.update({'original_name': d.get('job_id', None)})
        return initial


class JobsView(browsers.ResourceBrowserView):
    browser_class = project_browsers.ContainerBrowser
    template_name = "freezer_ui/jobs/browser.html"

    def get_jobs_data(self):
        jobs = []
        try:
            jobs = freezer_api.job_list(self.request)
        except Exception:
            msg = _('Unable to retrieve job file list.')
            exceptions.handle(self.request, msg)
        return jobs

    def get_status_data(self):
        job = []
        try:
            if self.kwargs['job_id']:
                job = freezer_api.actions_in_job(
                    self.request, self.kwargs['job_id'])

        except Exception:
            msg = _('Unable to retrieve instances for this job.')
            exceptions.handle(self.request, msg)
        return job


class ActionWorkflowView(workflows.WorkflowView):
    workflow_class = action_workflow.ConfigureAction
    success_url = reverse_lazy("horizon:freezer_ui:jobs:index")

    def get_context_data(self, **kwargs):
        context = super(ActionWorkflowView, self).get_context_data(**kwargs)
        job_id = self.kwargs['job_id']
        context['job_id'] = job_id
        return context

    def get_object(self, *args, **kwargs):
        ids = self.kwargs['job_id']
        try:
            action_id, job_id = ids.split('===')
        except ValueError:
            action_id = None
            job_id = self.kwargs['job_id']
        try:
            return freezer_api.job_get(self.request, job_id)
        except Exception:
            redirect = reverse("horizon:freezer_ui:jobs:index")
            msg = _('Unable to retrieve details.')
            exceptions.handle(self.request, msg, redirect=redirect)

    def is_update(self):
        return 'job_id' in self.kwargs and \
               bool(self.kwargs['job_id'])

    def get_initial(self, **kwargs):
        initial = super(ActionWorkflowView, self).get_initial()
        try:
            action_id, job_id = self.kwargs['job_id'].split('===')
        except ValueError:
            job_id = self.kwargs['job_id']
            action_id = None

        if self.is_update():
            initial.update({'original_name': None})
            job = self.get_object()[0]
            d = job.get_dict()
            for action in d['job_actions']:
                if action['action_id'] == action_id:
                    initial['mode'] = \
                        action['freezer_action'].get('mode', None)
                    initial['backup_name'] = \
                        action['freezer_action'].get('backup_name', None)
                    initial['mysql_conf'] = \
                        action['freezer_action'].get('mysql_conf', None)
                    initial['sql_server_conf'] = \
                        action['freezer_action'].get('sql_server_conf', None)
                    initial['path_to_backup'] = \
                        action['freezer_action'].get('path_to_backup', None)
                    initial['container'] = \
                        action['freezer_action'].get('container', None)
                    initial['restore_abs_path'] = \
                        action['freezer_action'].get('restore_abs_path', None)
                    initial['restore_from_host'] = \
                        action['freezer_action'].get('restore_from_host', None)
                    initial['restore_from_date'] = \
                        action['freezer_action'].get('restore_from_date', None)
                    initial['cinder_vol_id'] = \
                        action['freezer_action'].get('cinder_vol_id', None)
                    initial['nova_inst_id'] = \
                        action['freezer_action'].get('nova_inst_id', None)
                    initial['get_object'] = \
                        action['freezer_action'].get('get_object', None)
                    initial['dst_file'] = \
                        action['freezer_action'].get('dst_file', None)
                    initial['remove_older_than'] = \
                        action['freezer_action'].get('remove_older_than', None)
                    initial['remove_from_date'] = \
                        action['freezer_action'].get('remove_from_date', None)
                    initial['vssadmin'] = \
                        action['freezer_action'].get('vssadmin', None)
                    initial['lvm_auto_snap'] = \
                        action['freezer_action'].get('lvm_auto_snap', None)
                    initial['lvm_srcvol'] = \
                        action['freezer_action'].get('lvm_srcvol', None)
                    initial['lvm_snapname'] = \
                        action['freezer_action'].get('lvm_snapname', None)
                    initial['lvm_snapsize'] = \
                        action['freezer_action'].get('lvm_snapsize', None)
                    initial['lvm_dirmount'] = \
                        action['freezer_action'].get('lvm_dirmount', None)
                    initial['lvm_volgroup'] = \
                        action['freezer_action'].get('lvm_volgroup', None)
                    initial['log_file'] = \
                        action['freezer_action'].get('log_file', None)
                    initial['exclude'] = \
                        action['freezer_action'].get('exclude', None)
                    initial['proxy'] = \
                        action['freezer_action'].get('proxy', None)
                    initial['os_auth_ver'] = \
                        action['freezer_action'].get('os_auth_ver', None)
                    initial['upload_limit'] = \
                        action['freezer_action'].get('upload_limit', None)
                    initial['download_limit'] = \
                        action['freezer_action'].get('download_limit', None)
                    initial['optimize'] = \
                        action['freezer_action'].get('optimize', None)
                    initial['compression'] = \
                        action['freezer_action'].get('compression', None)
                    initial['max_segment_size'] = \
                        action['freezer_action'].get('max_segment_size', None)
                    initial['hostname'] = \
                        action['freezer_action'].get('hostname', None)
                    initial['encryption_password'] = \
                        action['freezer_action'].get('encryption_password',
                                                     None)
                    initial['no_incremental'] = \
                        action['freezer_action'].get('no_incremental', None)
                    initial['max_level'] = \
                        action['freezer_action'].get('max_level', None)
                    initial['always_level'] = \
                        action['freezer_action'].get('always_level', None)
                    initial['restart_always_level'] = \
                        action['freezer_action'].get('restart_always_level',
                                                     None)
                    initial['insecure'] = \
                        action['freezer_action'].get('insecure', None)
                    initial['dereference_symlink'] = \
                        action['freezer_action'].get('dereference_symlink',
                                                     None)
                    initial['dry_run'] = \
                        action['freezer_action'].get('dry_run', None)
                    initial['max_priority'] = \
                        action['freezer_action'].get('max_priority', None)
                    initial['max_retries'] = \
                        action.get('max_retries', None)
                    initial['max_retries_interval'] = \
                        action.get('max_retries_interval', None)
                    initial['mandatory'] = \
                        action.get('mandatory', None)
                    initial['action_id'] = action_id
            initial.update({'original_name': job.id})
        return initial


class SessionWorkflowView(workflows.WorkflowView):
    workflow_class = session_workflow.ConfigureSession

    def get_object(self, *args, **kwargs):
        ids = self.kwargs['job_id']
        try:
            action_id, job_id = ids.split('===')
        except ValueError:
            action_id = None
            job_id = self.kwargs['job_id']
        try:
            return freezer_api.job_get(self.request, job_id)
        except Exception:
            redirect = reverse("horizon:freezer_ui:jobs:index")
            msg = _('Unable to retrieve details.')
            exceptions.handle(self.request, msg, redirect=redirect)

    def is_update(self):
        return False

    def get_initial(self):
        initial = super(SessionWorkflowView, self).get_initial()
        initial.update({'original_name': None})
        job = self.get_object()[0]
        initial.update({'original_name': job.id})
        return initial
