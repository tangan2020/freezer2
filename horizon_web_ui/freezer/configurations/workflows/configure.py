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
from horizon import exceptions
from horizon import forms
from horizon import workflows
import openstack_dashboard.api as openstack_api
import openstack_dashboard.dashboards.freezer.api.api as freezer_api

LOG = logging.getLogger(__name__)


class BackupAction(workflows.Action):
    name = forms.CharField(label=_("Configuration Name"),
                           required=False)

    container_name = forms.CharField(label=_("Swift Container Name"),
                                     required=False)

    mode = forms.ChoiceField(choices=[('fs', _("Filesystem")),
                                      ('snapshot', _("Snapshot")),
                                      ('mongo', _("MongoDB")),
                                      ('mysql', _("MySQL")),
                                      ('mssql', _("Microsoft Sql Server"))],
                             help_text="Choose what you want to backup",
                             required=True)

    src_file = forms.CharField(label=_("Source File/Directory"),
                               help_text="The file or directory you want to ba"
                                         "ck up to Swift",
                               required=True)

    def handle(self, request, data):
        config = freezer_api.BackupConfiguration(data['name'])

        config.mode = data['mode']
        config.container_name = data['container_name']
        config.src_file = data['src_file']

        if data['original_name']:
            freezer_api.update_configuration(request, data['original_name'],
                                             config, data['instances'])
        else:
            freezer_api.save_configuration(request, config, data['instances'])

    class Meta(object):
        name = _("Backup")


class Backup(workflows.Step):
    action_class = BackupAction
    contributes = ('mode', 'name', 'container_name', 'src_file')
    depends_on = ('original_name',)


class OptionsAction(workflows.Action):
    levels = forms.IntegerField(label=_("Number of incremental backups"),
                                required=False)

    optimize = forms.ChoiceField(choices=[('speed', _("Speed (tar)")),
                                          ('bandwith',
                                           _("Bandwith/Space (rsync)"))],
                                 help_text="",
                                 label='Optimize for...',
                                 required=False)

    compression = forms.ChoiceField(
        choices=[('gzip', _("Minimum Compression (GZip/Zip)")),
                 ('bzip', _("Medium Compression (BZip2")),
                 ('xz', _("Maximum Compression (XZ)"))],
        help_text="",
        label='Compression Algorithm',
        required=False)

    class Meta(object):
        name = _("Options")


class Options(workflows.Step):
    action_class = OptionsAction


class ConfigureInstancesAction(workflows.MembershipAction):
    def __init__(self, request, *args, **kwargs):
        super(ConfigureInstancesAction, self).__init__(request,
                                                       *args,
                                                       **kwargs)

        default_role_field_name = self.get_default_role_field_name()
        self.fields[default_role_field_name] = forms.CharField(required=False)
        self.fields[default_role_field_name].initial = 'member'

        field_name = self.get_member_field_name('member')
        self.fields[field_name] = forms.MultipleChoiceField(required=False)

        all_instances = []
        try:
            all_instances, has_more = openstack_api.nova.server_list(request)
        except Exception:
            exceptions.handle(request,
                              _('Unable to retrieve list of instances.'))
        instances = [(i.id, i.name) for i in all_instances]

        self.fields[field_name].choices = instances

        # If we have a POST from the CreateFlavor workflow, the flavor id
        # isn't an existing flavor. For the UpdateFlavor case, we don't care
        # about the access list for the current flavor anymore as we're about
        # to replace it.
        if request.method == 'POST':
            return

        try:
            instances = freezer_api.get_instances_attached_to_config(request,
                                                                     '')
            inital_instances = [instance.id for instance in instances]
        except Exception:
            exceptions.handle(request,
                              'Unable to retrive list of configured instances'
                              '.')

        self.fields[field_name].initial = inital_instances

    class Meta(object):
        name = _("Instances")
        slug = "configure_instances"


class ConfigureInstances(workflows.UpdateMembersStep):
    action_class = ConfigureInstancesAction
    help_text = _(
        "Select the instances that will be backed up using this configuration"
        ".")
    available_list_title = _("All Instances")
    members_list_title = _("Selected Instances")
    no_available_text = _("No instances found.")
    no_members_text = _("No instances selected.")
    show_roles = False
    contributes = ("instances",)

    def contribute(self, data, context):
        if data:
            member_field_name = self.get_member_field_name('member')
            context['instances'] = data.get(member_field_name, [])
        return context


class ConfigureBackups(workflows.Workflow):
    slug = "configuration"
    name = _("Configuration")
    # finalize_button_name = _("Next")
    success_url = "horizon:freezer:configurations:index"
    # wizard = True
    default_steps = (Backup, Options, ConfigureInstances)
