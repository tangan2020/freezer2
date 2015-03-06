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

from django.core.urlresolvers import reverse
from django.utils.translation import ugettext_lazy as _

from horizon import workflows

from horizon import browsers
from horizon import exceptions
import openstack_dashboard.dashboards.freezer.api.api as freezer_api
import openstack_dashboard.dashboards.freezer.configurations.browsers as \
    project_browsers
import workflows.configure as configure_workflow


class ConfigureWorkflowView(workflows.WorkflowView):
    workflow_class = configure_workflow.ConfigureBackups

    def get_object(self, *args, **kwargs):
        name = self.kwargs['name']
        try:
            return freezer_api.get_backup_configuration(self.request, name)
        except Exception:
            redirect = reverse("horizon:freezer:configurations:index")
            msg = _('Unable to retrieve details.')
            exceptions.handle(self.request, msg, redirect=redirect)

    def is_update(self):
        return 'name' in self.kwargs and bool(self.kwargs['name'])

    def get_initial(self):
        initial = super(ConfigureWorkflowView, self).get_initial()
        if self.is_update():
            config = self.get_object()
            initial.update(config.__dict__)
            initial.update({'original_name': config.name})
        else:
            initial.update({'original_name': None})
        return initial


class BackupConfigsView(browsers.ResourceBrowserView):
    browser_class = project_browsers.ContainerBrowser
    template_name = "freezer/configurations/browser.html"

    def get_backup_configuration_data(self):
        return freezer_api.get_all_backup_configurations(self.request)

    def get_instances_data(self):
        if self.kwargs['name']:
            return freezer_api.get_instances_attached_to_config(self.request,
                                                                self.kwargs[
                                                                    'name'])
        else:
            return []
