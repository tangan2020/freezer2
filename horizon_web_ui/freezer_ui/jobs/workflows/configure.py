# Copyright 2012 United States Government as represented by the
# Administrator of the National Aeronautics and Space Administration.
# All Rights Reserved.
#
# Copyright 2012 Nebula, Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#    License for the specific language governing permissions and limitations
#    under the License.

import datetime
import logging

from django.utils.translation import ugettext_lazy as _
from horizon import exceptions
from horizon import forms
from horizon import workflows

import horizon_web_ui.freezer_ui.api.api as freezer_api


LOG = logging.getLogger(__name__)


class ActionJobAction(workflows.MembershipAction):
    def __init__(self, request, *args, **kwargs):
        super(ActionJobAction, self).__init__(request,
                                              *args,
                                              **kwargs)

        err_msg_configured = 'Unable to retrieve list of actions.'
        err_msg_all = 'Unable to retrieve list of actions.'

        default_role_field_name = self.get_default_role_field_name()
        self.fields[default_role_field_name] = forms.CharField(required=False)
        self.fields[default_role_field_name].initial = 'member'

        field_name = self.get_member_field_name('member')
        self.fields[field_name] = forms.MultipleChoiceField(required=False)

        all_clients = []
        try:
            # all_clients = freezer_api.client_list(request)
            pass
        except Exception:
            exceptions.handle(request, err_msg_all)

        clients = [(c.client_id, c.name) for c in all_clients]

        self.fields[field_name].choices = clients

        if request.method == 'POST':
            return

        initial_clients = []
        try:
            original_name = args[0].get('original_name', None)
            if original_name:
                configured_clients = \
                    freezer_api.clients_in_job(request, original_name)
                initial_clients = [client.id for client in configured_clients]
        except Exception:
            exceptions.handle(request, err_msg_configured)

        self.fields[field_name].initial = initial_clients

    class Meta(object):
        name = _("Actions")
        slug = "select_actions"


class ActionJob(workflows.UpdateMembersStep):
    action_class = ActionJobAction
    help_text = _(
        "Select the clients that will be backed up using this configuration.")
    available_list_title = _("All Actions")
    members_list_title = _("Selected Actions")
    no_available_text = _("No actions found.")
    no_members_text = _("No actions selected.")
    show_roles = False
    contributes = ("actions",)

    def contribute(self, data, context):
        if data:
            member_field_name = self.get_member_field_name('member')
            context['actions'] = data.get(member_field_name, [])
        return context


class ActionClientsAction(workflows.MembershipAction):
    def __init__(self, request, *args, **kwargs):
        super(ActionClientsAction, self).__init__(request,
                                                  *args,
                                                  **kwargs)

        err_msg_configured = 'Unable to retrieve list of clients.'
        err_msg_all = 'Unable to retrieve list of actions.'

        default_role_field_name = self.get_default_role_field_name()
        self.fields[default_role_field_name] = forms.CharField(required=False)
        self.fields[default_role_field_name].initial = 'member'

        field_name = self.get_member_field_name('member')
        self.fields[field_name] = forms.MultipleChoiceField(required=False)

        all_clients = []
        try:
            all_clients = freezer_api.client_list(request)
            pass
        except Exception:
            exceptions.handle(request, err_msg_all)

        clients = [(c.client_id, c.name) for c in all_clients]

        self.fields[field_name].choices = clients

        if request.method == 'POST':
            return

        initial_clients = []
        try:
            original_name = args[0].get('original_name', None)
            if original_name:
                configured_clients = \
                    freezer_api.clients_in_job(request, original_name)
                initial_clients = [client.id for client in configured_clients]
        except Exception:
            exceptions.handle(request, err_msg_configured)

        self.fields[field_name].initial = initial_clients

    class Meta(object):
        name = _("Clients")
        slug = "select_clients"


class ActionClients(workflows.UpdateMembersStep):
    action_class = ActionClientsAction
    help_text = _(
        "Select the clients that will be backed up using this configuration.")
    available_list_title = _("All Clients")
    members_list_title = _("Selected Clients")
    no_available_text = _("No clients found.")
    no_members_text = _("No clients selected.")
    show_roles = False
    contributes = ("clients",)

    def contribute(self, data, context):
        if data:
            member_field_name = self.get_member_field_name('member')
            context['clients'] = data.get(member_field_name, [])
        return context


class SchedulingConfigurationAction(workflows.Action):
    start_datetime = forms.CharField(
        label=_("Start Date and Time"),
        required=False,
        help_text=_(""))

    interval = forms.CharField(
        label=_("Interval"),
        required=False,
        help_text=_(""))

    end_datetime = forms.CharField(
        label=_("End Date and Time"),
        required=False,
        help_text=_(""))

    def __init__(self, request, context, *args, **kwargs):
        self.request = request
        self.context = context
        super(SchedulingConfigurationAction, self).__init__(
            request, context, *args, **kwargs)

    def clean(self):
        cleaned_data = super(SchedulingConfigurationAction, self).clean()
        self._check_start_datetime(cleaned_data)
        self._check_end_datetime(cleaned_data)
        return cleaned_data

    def _validate_iso_format(self, start_date):
        try:
            return datetime.datetime.strptime(
                start_date, "%Y-%m-%dT%H:%M:%S")
        except ValueError:
            return False

    def _check_start_datetime(self, cleaned_data):
        if cleaned_data.get('start_datetime') and not \
                self._validate_iso_format(cleaned_data.get('start_datetime')):
            msg = _("Start date time is not in ISO format.")
            self._errors['start_datetime'] = self.error_class([msg])

    def _check_end_datetime(self, cleaned_data):
        if cleaned_data.get('end_datetime') and not \
                self._validate_iso_format(cleaned_data.get('end_datetime')):
            msg = _("End date time is not in ISO format.")
            self._errors['end_datetime'] = self.error_class([msg])

    class Meta(object):
        name = _("Scheduling")
        help_text_template = "freezer_ui/jobs" \
                             "/_scheduling.html"


class SchedulingConfiguration(workflows.Step):
    action_class = SchedulingConfigurationAction
    contributes = ('start_datetime',
                   'interval',
                   'end_datetime')


class InfoConfigurationAction(workflows.Action):
    description = forms.CharField(
        label=_("Job Name"),
        help_text="Set a short description for this job",
        required=True)

    tag = forms.CharField(
        label=_("Tag Name"),
        help_text="Identify this job as a part of a session",
        required=False)

    class Meta(object):
        name = _("Job Info")


class InfoConfiguration(workflows.Step):
    action_class = InfoConfigurationAction
    contributes = ('description', 'tag')


class ConfigureJob(workflows.Workflow):
    slug = "job"
    name = _("Job Configuration")
    finalize_button_name = _("Save")
    success_message = _('Job file saved correctly.')
    failure_message = _('Unable to save job file.')
    success_url = "horizon:freezer_ui:jobs:index"

    default_steps = (InfoConfiguration,
                     ActionJob,
                     ActionClients,
                     SchedulingConfiguration)

    def handle(self, request, context):
        try:
            return True
        except Exception:
            exceptions.handle(request)
            return False
