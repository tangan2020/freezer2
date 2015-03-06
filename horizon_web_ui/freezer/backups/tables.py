# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#  WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#  License for the specific language governing permissions and limitations
#  under the License.

from django.utils import safestring
from django.utils.translation import ugettext_lazy as _
from horizon import messages
from horizon import tables
from openstack_dashboard import api
from openstack_dashboard.dashboards.freezer.api import api as freezer_api


LOADING_IMAGE = safestring.mark_safe(
    '<img src="/static/dashboard/img/loading.gif" />')


class VMsAjaxUpdateRow(tables.Row):
    ajax = True

    def get_data(self, request, backup_id):
        backup = freezer_api.get_backup(request, backup_id)
        backup.instance_name = api.nova.server_get(request,
                                                   backup.instance_id).name
        return backup


def is_loaded(i):
    return hasattr(i, 'instance_name')


class Restore(tables.Action):
    name = "restore"
    verbose_name = _("Restore")

    def single(self, table, request, instance):
        messages.info(request, "Needs to be implemented")

    def allowed(self, request, instance):
        return is_loaded(instance)


class BackupsTable(tables.DataTable):
    METADATA_LOADED_CHOICES = (
        (False, None),
        (True, True),
    )

    id = tables.Column("instance_id", verbose_name=_("Instance Id"))
    name = tables.Column(
        lambda i: i.instance_name if is_loaded(i) else LOADING_IMAGE,
        verbose_name=_("Instance Name"))
    backup_name = tables.Column('backup_name', verbose_name=_("Backup Name"))
    created = tables.Column("created", verbose_name=_("Created"))

    metadata_loaded = tables.Column(is_loaded,
                                    status=True,
                                    status_choices=METADATA_LOADED_CHOICES,
                                    hidden=True)

    def get_object_id(self, backup):
        return backup.id

    class Meta(object):
        name = "vms"
        verbose_name = _("Backups")
        row_class = VMsAjaxUpdateRow
        status_columns = ['metadata_loaded', ]
        row_actions = (Restore,)
