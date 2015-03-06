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
from horizon import tables
from freezer_ui.django_utils import timestamp_to_string


class RestoresTable(tables.DataTable):
    METADATA_LOADED_CHOICES = (
        (False, None),
        (True, True),
    )

    name = tables.Column("hostname", verbose_name=_("Hostname"))
    description = tables.Column("description", verbose_name=_("Description"))
    backup_name = tables.Column('backup_name', verbose_name=_("Backup Name"))
    restored = tables.Column("restored", verbose_name=_("Backup Restored"),
                             filters=[timestamp_to_string])
    created = tables.Column("created", verbose_name=_("Backup Created"),
                            filters=[timestamp_to_string])

    def get_object_id(self, restore):
        return restore.id

    class Meta(object):
        name = "restores"
        verbose_name = _("Restore History")


