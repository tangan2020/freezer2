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


class InfoConfigurationAction(workflows.Action):
    session = forms.ChoiceField(
        label=_("Session Name"),
        help_text="Set a session for this job",
        required=True)

    original_name = forms.CharField(
        widget=forms.HiddenInput(),
        required=False)

    def populate_session_choices(self, request, context):
        sessions = freezer_api.session_list(request)
        sessions = [(s.session_id, s.description) for s in sessions]
        return sessions

    class Meta(object):
        name = _("Session")
        slug = "session_info"


class InfoConfiguration(workflows.Step):
    action_class = InfoConfigurationAction
    contributes = ('session',
                   'original_name')


class ConfigureSession(workflows.Workflow):
    slug = "session"
    name = _("Session Configuration")
    finalize_button_name = _("Save")
    success_message = _('Session saved correctly.')
    failure_message = _('Unable to save session.')
    success_url = "horizon:freezer_ui:jobs:index"
    default_steps = (InfoConfiguration,)

    def handle(self, request, context):
        try:
            freezer_api.job_add_to_session(request,
                                           context['original_name'],
                                           context['session'])
            return True
        except Exception:
            exceptions.handle(request)
            return False
