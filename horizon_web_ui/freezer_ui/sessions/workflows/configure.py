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

import logging
from django.utils.translation import ugettext_lazy as _
import datetime
from horizon import exceptions
from horizon import forms
from horizon import workflows

import horizon_web_ui.freezer_ui.api.api as freezer_api


LOG = logging.getLogger(__name__)


class SchedulingConfigurationAction(workflows.Action):
    schedule_start_datetime = forms.CharField(
        label=_("Start Date and Time"),
        required=False,
        help_text=_(""))

    schedule_interval = forms.CharField(
        label=_("Interval"),
        required=False,
        help_text=_("Repeat this configuration in a minutes interval."))

    schedule_end_datetime = forms.CharField(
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
        self._check_schedule_start_datetime(cleaned_data)
        self._check_schedule_end_datetime(cleaned_data)
        return cleaned_data

    def _validate_iso_format(self, start_date):
        try:
            return datetime.datetime.strptime(
                start_date, "%Y-%m-%dT%H:%M:%S")
        except ValueError:
            return False

    def _check_schedule_start_datetime(self, cleaned_data):
        if cleaned_data.get('schedule_start_datetime') and not \
                self._validate_iso_format(cleaned_data.get('schedule_start_datetime')):
            msg = _("Start date time is not in ISO format.")
            self._errors['schedule_start_datetime'] = self.error_class([msg])

    def _check_schedule_end_datetime(self, cleaned_data):
        if cleaned_data.get('schedule_end_datetime') and not \
                self._validate_iso_format(cleaned_data.get('schedule_end_datetime')):
            msg = _("End date time is not in ISO format.")
            self._errors['schedule_end_datetime'] = self.error_class([msg])

    class Meta(object):
        name = _("Scheduling")
        slug = "scheduling"
        help_text_template = "freezer_ui/jobs" \
                             "/_scheduling.html"


class SchedulingConfiguration(workflows.Step):
    action_class = SchedulingConfigurationAction
    contributes = ('schedule_start_datetime',
                   'schedule_interval',
                   'schedule_end_datetime')


class InfoConfigurationAction(workflows.Action):
    description = forms.CharField(
        label=_("Session Name"),
        help_text="Set a short description for this session",
        required=True)

    original_name = forms.CharField(
        widget=forms.HiddenInput(),
        required=False)

    class Meta(object):
        name = _("Session Info")
        slug = "info"


class InfoConfiguration(workflows.Step):
    action_class = InfoConfigurationAction
    contributes = ('description',
                   'original_name')


class ConfigureSession(workflows.Workflow):
    slug = "session"
    name = _("Session Configuration")
    finalize_button_name = _("Save")
    success_message = _('Job file saved correctly.')
    failure_message = _('Unable to save job file.')
    success_url = "horizon:freezer_ui:sessions:index"
    default_steps = (InfoConfiguration,
                     SchedulingConfiguration)

    def handle(self, request, context):
        try:
            if context['original_name'] == '':
                return freezer_api.session_create(
                    request,
                    description=context['description'],
                    start_datetime=context['schedule_start_datetime'],
                    interval=context['schedule_interval'],
                    end_datetime=context['schedule_end_datetime'])
        except Exception:
            exceptions.handle(request)
            return False
