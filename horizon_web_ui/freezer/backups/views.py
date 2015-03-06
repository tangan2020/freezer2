# Licensed under the Apache License, Version 2.0 (the "License"); you may
#  not use this file except in compliance with the License. You may obtain
#  a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#  WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#  License for the specific language governing permissions and limitations
#  under the License.

from horizon import tables

from django.utils.translation import ugettext_lazy as _
from openstack_dashboard.dashboards.freezer.api import api as freezer_api
from openstack_dashboard.dashboards.freezer.backups \
    import tables as freezer_tables


class IndexView(tables.DataTableView):
    name = _("Backups")
    slug = "backups"
    table_class = freezer_tables.BackupsTable
    template_name = ("freezer/backups/index.html")

    def has_more_data(self, table):
        return self._has_more

    def get_data(self):
        backups, self._has_more = freezer_api.get_all_backups(self.request)

        return backups


