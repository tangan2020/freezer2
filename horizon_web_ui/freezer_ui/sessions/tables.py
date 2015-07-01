# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#  License for the specific language governing permissions and limitations
#  under the License.

import datetime
from django import shortcuts
from django.utils import safestring
from django.utils.translation import ugettext_lazy as _
from django.utils.translation import ungettext_lazy

from horizon import messages
from horizon import tables
from horizon.utils.urlresolvers import reverse

import horizon_web_ui.freezer_ui.api.api as freezer_api
from horizon_web_ui.freezer_ui.django_utils import timestamp_to_string


class CreateSession(tables.LinkAction):
    name = "create"
    verbose_name = _("Create Session")
    url = "horizon:freezer_ui:sessions:create"
    classes = ("ajax-modal",)
    icon = "plus"


def get_backup_configs_link(session):
    return reverse('horizon:freezer_ui:sessions:index',
                   kwargs={'job_id': session.session_id})



class SessionsTable(tables.DataTable):
    description = tables.Column("description",
                                link=get_backup_configs_link,
                                verbose_name=_("Session Name"))

    def get_object_id(self, session_config):
        session_id = session_config.session_id
        # job_id = None
        # for k, v in session_config.jobs.iteritems():
        #     job_id = k
        # ids = '{0}==={1}'.format(session_id, job_id)
        # return ids
        return session_id

    class Meta(object):
        name = "sessions"
        verbose_name = _("Session")
        table_actions = (CreateSession,)
        footer = False
        multi_select = False
        row_actions = ()


class JobsTable(tables.DataTable):
    job = tables.Column('session_id',
                        verbose_name=_("Job Name"))

    def get_object_id(self, container):
        # ids = '{0}==={1}'.format(container.action_id, container.job_id)
        return container.job_id

    class Meta(object):
        name = "status"
        verbose_name = _("Status")
        table_actions = ()
        row_actions = ()
        footer = False
        multi_select = True
