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

from horizon import workflows

from horizon import browsers
from horizon import exceptions
import horizon_web_ui.freezer_ui.api.api as freezer_api
import horizon_web_ui.freezer_ui.jobs.browsers as project_browsers
import workflows.configure as configure_workflow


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
            initial['job_id'] = d['job_action'].get('job_id', None)
            initial['client_id'] = d.get('client_id', None)
            initial['mode'] = d['job_action'].get('mode', None)
            initial['original_name'] = d.get('job_id', None)
            initial['backup_name'] = d['job_action'].get('backup_name', None)
            initial['mysql_conf'] = d['job_action'].get('mysql_conf', None)
            initial['sql_server_conf'] = d['job_action'].get('sql_server_conf', None)
            initial['path_to_backup'] = d['job_action'].get('path_to_backup', None)
            initial['container'] = d['job_action'].get('container', None)
            initial['restore_abs_path'] = d['job_action'].get('restore_abs_path', None)
            initial['restore_from_host'] = d['job_action'].get('restore_from_host', None)
            initial['restore_from_date'] = d['job_action'].get('restore_from_date', None)
            initial['advanced_configuration'] = d['job_action'].get('advanced_configuration', None)
            initial['is_windows'] = d['job_action'].get('is_windows', None)
            initial['use_snapshot'] = d['job_action'].get('use_snapshot', None)
            initial['vssadmin'] = d['job_action'].get('vssadmin', None)
            initial['lvm_auto_snap'] = d['job_action'].get('lvm_auto_snap', None)
            initial['lvm_srcvol'] = d['job_action'].get('lvm_srcvol', None)
            initial['lvm_snapname'] = d['job_action'].get('lvm_snapname', None)
            initial['lvm_snapsize'] = d['job_action'].get('lvm_snapsize', None)
            initial['lvm_dirmount'] = d['job_action'].get('lvm_dirmount', None)
            initial['lvm_volgroup'] = d['job_action'].get('lvm_volgroup', None)
            initial['get_object'] = d['job_action'].get('get_object', None)
            initial['dst_file'] = d['job_action'].get('dst_file', None)
            initial['remove_older_than'] = d['job_action'].get('remove_older_than', None)
            initial['remove_from_date'] = d['job_action'].get('remove_from_date', None)
            initial['insecure'] = d['job_action'].get('insecure', None)
            initial['os_auth_ver'] = d['job_action'].get('os_auth_ver', None)
            initial['dry_run'] = d['job_action'].get('dry_run', None)
            initial['upload_limit'] = d['job_action'].get('upload_limit', None)
            initial['cinder_vol_id'] = d['job_action'].get('cinder_vol_id', None)
            initial['nova_inst_id'] = d['job_action'].get('nova_inst_id', None)
            initial['download_limit'] = d['job_action'].get('download_limit', None)
            initial['optimize'] = d['job_action'].get('optimize', None)
            initial['compression'] = d['job_action'].get('compression', None)
            initial['max_segment_size'] = d['job_action'].get('max_segment_size', None)
            initial['hostname'] = d['job_action'].get('hostname', None)
            initial['no_incremental'] = d['job_action'].get('no_incremental', None)
            initial['max_level'] = d['job_action'].get('max_level', None)
            initial['always_level'] = d['job_action'].get('always_level', None)
            initial['restart_always_level'] = d['job_action'].get('restart_always_level', None)
            initial['encryption_password'] = d['job_action'].get('encryption_password', None)
            initial['exclude'] = d['job_action'].get('exclude', None)
            initial['log_file'] = d['job_action'].get('log_file', None)
            initial['upload'] = d['job_action'].get('upload', None)
            initial['proxy'] = d['job_action'].get('proxy', None)
            initial['dereference_symlink'] = d['job_action'].get('dereference_symlink', None)
            initial['max_priority'] = d['job_action'].get('max_priority', None)
            initial['quiet'] = d['job_action'].get('quiet', None)
            initial['start_datetime'] = d['job_schedule'].get('schedule_start_date', None)
            initial['interval'] = d['job_schedule'].get('schedule_interval', None)
            if initial['interval']:
                initial['continuous'] = True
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
                job = freezer_api.clients_in_job(
                    self.request, self.kwargs['job_id'])

        except Exception:
            msg = _('Unable to retrieve instances for this job.')
            exceptions.handle(self.request, msg)
        return job
