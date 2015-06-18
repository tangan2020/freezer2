# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#  WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#  License for the specific language governing permissions and limitations
#  under the License.

from django.utils.translation import ugettext_lazy as _
from django.core.urlresolvers import reverse

from horizon import tables
from horizon.utils import functions as utils

from horizon_web_ui.freezer_ui.django_utils import timestamp_to_string


class Start(tables.LinkAction):
    name = "start"
    verbose_name = _("Start Client")
    classes = ("ajax-modal", "btn-launch")
    ajax = True

    def get_link_url(self, datum=None):
        return reverse("horizon:freezer_ui:backups:restore",
                       kwargs={'backup_id': datum.id})

    def allowed(self, request, instance):
        return True  # is_loaded(instance)


class Stop(tables.LinkAction):
    name = "stop"
    verbose_name = _("Stop Client")
    classes = ("ajax-modal", "btn-launch")
    ajax = True

    def get_link_url(self, datum=None):
        return reverse("horizon:freezer_ui:backups:restore",
                       kwargs={'backup_id': datum.id})

    def allowed(self, request, instance):
        return True  # is_loaded(instance)


class ChangePollInterval(tables.LinkAction):
    name = "change_poll_interval"
    verbose_name = _("Change Poll Interval")
    classes = ("ajax-modal", "btn-launch")
    ajax = True

    def get_link_url(self, datum=None):
        return reverse("horizon:freezer_ui:backups:restore",
                       kwargs={'backup_id': datum.id})

    def allowed(self, request, instance):
        return True  # is_loaded(instance)



class Filter(tables.FilterAction):
    filter_type = "server"
    filter_choices = (("contains", "Contains", True),)


class ClientsTable(tables.DataTable):

    client_id = tables.Column("client_id", verbose_name=_("Client ID"))
    hostname = tables.Column("hostname", verbose_name=_("Hostname"))
    status = tables.Column("status", verbose_name=_("Status"))

    def __init__(self, *args, **kwargs):
        super(ClientsTable, self).__init__(*args,  **kwargs)

    class Meta(object):
        name = "clients"
        verbose_name = _("Clients")
        row_actions = (Start, Stop, ChangePollInterval,)
        table_actions = (Filter,)
        multi_select = False
