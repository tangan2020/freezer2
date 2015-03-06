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
import freezer_ui.api.api as freezer_api
import freezer_ui.configurations.browsers as project_browsers
import workflows.configure as configure_workflow

from utils import Configuration
from utils import Client


LOG = logging.getLogger(__name__)


class ConfigureWorkflowView(workflows.WorkflowView):
    workflow_class = configure_workflow.ConfigureBackups

    def get_object(self, *args, **kwargs):
        config_id = self.kwargs['config_id']
        try:
            return freezer_api.get_backup_configuration(self.request,
                                                        config_id)
        except Exception:
            redirect = reverse("horizon:freezer_ui:configurations:index")
            msg = _('Unable to retrieve details.')
            exceptions.handle(self.request, msg, redirect=redirect)

    def is_update(self):
        return 'config_id' in self.kwargs and bool(self.kwargs['config_id'])

    def get_initial(self):
        initial = super(ConfigureWorkflowView, self).get_initial()
        if self.is_update():
            initial.update({'original_name': None})
            config = self.get_object()
            initial.update(config.__dict__)
            initial.update({'original_name': config.name})


class BackupConfigsView(browsers.ResourceBrowserView):
    browser_class = project_browsers.ContainerBrowser
    template_name = "freezer_ui/configurations/browser.html"

    def get_backup_configuration_data(self):
        configurations = []
        try:
            configurations = freezer_api.get_configurations(self.request)
        except Exception:
            msg = _('Unable to retrieve configuration file list.')
            exceptions.handle(self.request, msg)
        return configurations

    def get_instances_data(self):  # why this name?
        clients = []
        try:
            if self.kwargs['config_id']:
                configuration = freezer_api.get_clients_from_config(
                    self.request, self.kwargs['config_id'])

                for client in configuration:
                    for c in client.data_dict['config_file']['clients']:
                        clients.append(Client(c))

                # query the the backup metadata to get the last backup
        except Exception:
            msg = _('Unable to retrieve instances for this configuration.')
            exceptions.handle(self.request, msg)
        return clients
