# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.

from django.core.urlresolvers import reverse
from django.utils import safestring
from django.utils.translation import ugettext_lazy as _
from horizon import tables


class Restore(tables.LinkAction):
    name = "restore"
    verbose_name = _("Restore")
    classes = ("ajax-modal", "btn-launch")
    ajax = True

    def get_link_url(self, datum=None):
        return reverse("horizon:freezer_ui:backups:restore",
                       kwargs={'backup_id': datum.id})

    def allowed(self, request, instance):
        return True  # is_loaded(instance)


class BackupFilter(tables.FilterAction):
    filter_type = "server"
    filter_choices = (("before", "Created before", True),
                      ("after", "Created after", True),
                      ("between", "Created between", True),
                      ("contains", "Contains text", True))


def icons(backup):
    result = []

    placeholder = '<i class="fa fa-fw"></i>'

    level_txt = "Level: {} ({} backup) out of {}".format(
        backup.level, "Full" if backup.level == 0 else "Incremental",
        backup.max_level)
    result.append(
        '<i class="fa fa-fw fa-custom-number" title="{}">{}</i>'.format(
            level_txt, backup.level))

    if backup.encrypted:
        result.append(
            '<i class="fa fa-lock fa-fw" title="Backup is encrypted"></i>')
    else:
        result.append(placeholder)

    if int(backup.total_broken_links) > 0:
        result.append(
            '<i class="fa fa-chain-broken fa-fw" title="There are {} broken '
            'links in this backup"></i>'.format(backup.total_broken_links))
    else:
        result.append(placeholder)

    if backup.excluded_files:
        result.append(
            '<i class="fa fa-minus-square fa-fw" title="{} files have been exc'
            'luded from this backup"></i>'.format(len(backup.excluded_files)))
    else:
        result.append(placeholder)

    return safestring.mark_safe("".join(result))


def backup_detail_view(client):
    return reverse("horizon:freezer_ui:clients:detail", args=[client.client_id])


class ClientsTable(tables.DataTable):
    client_id = tables.Column('client_id',
                              verbose_name=_("Client ID"),
                              link=backup_detail_view)
    hostname = tables.Column('hostname',
                             verbose_name=_("Hostname"))

    def __init__(self, *args, **kwargs):
        super(ClientsTable, self).__init__(*args,  **kwargs)

    def get_object_id(self, client):
        return client.client_id

    class Meta(object):
        name = "clients"
        verbose_name = _("Clients")
        row_actions = ()
        table_actions = ()
        multi_select = False
