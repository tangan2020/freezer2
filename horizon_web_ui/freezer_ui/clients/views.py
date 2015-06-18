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

from django.utils.translation import ugettext_lazy as _

from horizon import tables
from horizon_web_ui.freezer_ui.clients import tables as clients_table
from horizon_web_ui.freezer_ui.api import api as freezer_api


class IndexView(tables.DataTableView):
    name = _("Clients")
    slug = "clients"
    table_class = clients_table.ClientsTable
    template_name = "freezer_ui/clients/index.html"

    def get_data(self):
        clients = freezer_api.client_list(
            self.request,
            # offset=self.table.offset,
            # time_after=filter['from'],
            # time_before=filter['to'],
            # text_match=filter['contains']
        )
        
        return clients
