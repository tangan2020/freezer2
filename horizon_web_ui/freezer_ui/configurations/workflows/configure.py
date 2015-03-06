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
from django.views.decorators.debug import sensitive_variables  # noqa
from django import shortcuts
from horizon import exceptions
from horizon import forms
from horizon import workflows

import openstack_dashboard.api as openstack_api

import freezer_ui.api.api as freezer_api

LOG = logging.getLogger(__name__)


class BackupAction(workflows.Action):
    name = forms.CharField(label=_("Configuration Name"),
                           required=True)

    container_name = forms.ChoiceField(label=_("Swift Container Name"),
                                       required=True)

    mode = forms.ChoiceField(help_text="Choose what you want to backup",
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
                                             config, data['clients'])
        else:
            freezer_api.save_configuration(request, config, data['clients'])

    class Meta(object):
        name = _("Backup")

    def populate_container_name_choices(self, request, context):
        return [
            ('dummy_container', _("Dummy Container")),
        ]

    def populate_mode_choices(self, request, context):
        return [
            ('fs', _("File system")),
            ('snapshot', _("Snapshot")),
            ('mongo', _("MongoDB")),
            ('mysql', _("MySQL")),
            ('mssql', _("Microsoft SQL Server")),
            ('elastic', _("ElasticSearch")),
            ('postgres', _("Postgres")),
        ]


class Backup(workflows.Step):
    action_class = BackupAction
    contributes = ('mode', 'name', 'container_name', 'src_file')
    depends_on = ('original_name',)


class OptionsAction(workflows.Action):
    levels = forms.IntegerField(label=_("Number of incremental backups"),
                                initial=0,
                                help_text="Set the backup level used with tar"
                                          " to implement incremental backup. "
                                          "If a level 1 is specified but no "
                                          "level 0 is already available, a "
                                          "level 0 will be done and "
                                          "subsequently backs to level 1. "
                                          "Default 0 (No Incremental)"),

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
        label='Compression Level',
        required=False)

    encryption_password = forms.CharField(label=_("Encryption Password"),
                                          widget=forms.PasswordInput(),
                                          help_text="",
                                          required=False)

    class Meta(object):
        name = _("Options")


class Options(workflows.Step):
    action_class = OptionsAction
    contributes = ('levels', 'optimize', 'compression', 'encryption_password')


class ConfigureClientsAction(workflows.MembershipAction):
    def __init__(self, request, *args, **kwargs):
        super(ConfigureClientsAction, self).__init__(request, *args, **kwargs)

        default_role_field_name = self.get_default_role_field_name()
        self.fields[default_role_field_name] = forms.CharField(required=False)
        self.fields[default_role_field_name].initial = 'member'

        field_name = self.get_member_field_name('member')
        self.fields[field_name] = forms.MultipleChoiceField(required=False)

        # if request.method == 'POST':
        #    return

        try:
            clients = freezer_api.get_clients_list2(request)
            choices_clients = [(client.client_id, client.name) for client in clients]
            initial_clients = choices_clients
        except Exception as e:
            # choices_clients = []
            # initial_clients = []
            exceptions.handle(request,
                              'Unable to retrive list of configured instances'
                              '.')

        self.fields[field_name].choices = choices_clients

        self.fields[field_name].initial = initial_clients

    class Meta(object):
        name = _("Clients")
        slug = "configure_clients"
        # permissions = ("!",)


class ConfigureClients(workflows.UpdateMembersStep):
    action_class = ConfigureClientsAction
    help_text = _(
        "Select the clients that will be backed up using this configuration.")
    available_list_title = _("All Clients")
    members_list_title = _("Selected Clients")
    no_available_text = _("No clients found.")
    no_members_text = _("No clients selected.")
    show_roles = False
    contributes = ("clients",)

    def contribute(self, data, context):
        if data:
            member_field_name = self.get_member_field_name('member')
            context['clients'] = data.get(member_field_name, [])
            context['original_name'] = ''
        return context


class SchedulingConfigurationAction(workflows.Action):
    days = forms.MultipleChoiceField(label=_("Days"),
                                     required=False,
                                     widget=forms.CheckboxSelectMultiple(),
                                     help_text=_("Which days the backup "
                                                 "will execute"))

    time = forms.TimeField(label=_("Time"),
                           required=False,
                           help_text=_("What time the backup "
                                       "will execute. e.g. 23:59"))

    def populate_days_choices(self, request, context):
        return [
            ('monday', _("Monday")),
            ('tuesday', _("Tuesday")),
            ('wednesday', _("Wednesday")),
            ('thursday', _("Thursday")),
            ('friday', _("Friday")),
            ('saturday', _("Saturday")),
            ('sunday', _("Sunday"))
        ]

    class Meta(object):
        name = _("Scheduling")


class SchedulingConfigurationAction2(workflows.Action):
    start_datetime = forms.CharField(label=_("Start Date and Time"),
                                     required=False,
                                     help_text=_("Set a start date and time"
                                                 "for backups"))

    repeat = forms.CharField(label=_("Repeat After"),
                             required=False,
                             help_text=_("Repeat this configuration in an "
                                         "interval. e.g. 24 hours"))

    class Meta(object):
        name = _("Scheduling")


class SchedulingConfiguration(workflows.Step):
    # action_class = SchedulingConfigurationAction
    action_class = SchedulingConfigurationAction2
    contributes = ('start_datetime', 'repeat',)


class AdvancedConfigurationAction(workflows.Action):
    exclude = forms.CharField(label=_("Exclude Files"),
                              help_text="Exclude files, given as a PATTERN.Ex:"
                                        " --exclude '*.log' will exclude any "
                                        "file with name ending with .log. "
                                        "Default no exclude",
                              required=False)
    log_file = forms.CharField(label=_("Log File Path"),
                               help_text="Set log file. By default logs to "
                                         "/var/log/freezer.log If that file "
                                         "is not writable, freezer tries to "
                                         "log to ~/.freezer/freezer.log",
                               required=False)

    proxy = forms.CharField(label=_("Proxy URL"),
                            help_text="Enforce proxy that alters system "
                                      "HTTP_PROXY and HTTPS_PROXY",
                            widget=forms.URLInput(),
                            required=False)

    max_priority = forms.BooleanField(label=_("Max Priority"),
                                      help_text="Set the cpu process to the "
                                                "highest priority (i.e. -20 "
                                                "on Linux) and real-time for "
                                                "I/O. The process priority "
                                                "will be set only if nice and "
                                                "ionice are installed Default "
                                                "disabled. Use with caution.",
                                      widget=forms.CheckboxInput(),
                                      required=False)

    class Meta(object):
        name = _("Advanced Configuration")


class AdvancedConfiguration(workflows.Step):
    action_class = AdvancedConfigurationAction
    contributes = ('exclude', 'log_file', 'proxy', 'max_priority')


class ConfigureBackups(workflows.Workflow):
    slug = "configuration"
    name = _("Configuration")
    finalize_button_name = _("Save")
    success_message = _('Configuration file saved correctly.')
    failure_message = _('Unable to save configuration file.')
    success_url = "horizon:freezer_ui:configurations:index"

    default_steps = (Backup,
                     Options,
                     ConfigureClients,
                     SchedulingConfiguration,
                     AdvancedConfiguration)

    @sensitive_variables('encryption_password')
    def handle(self, request, context):
        print 'CLIENTS'
        print context['clients']
        try:
            freezer_api.create_configuration_file(
                request,
                name=context['name'],
                container_name=context['container_name'],
                src_file=context['src_file'],
                levels=context['levels'],
                optimize=context['optimize'],
                compression=context['compression'],
                encryption_password=context['encryption_password'],
                clients=context['clients'],  # save the name of the client
                start_datetime=context['start_datetime'],
                repeat=context['repeat'],
                exclude=context['exclude'],
                log_file=context['log_file'],
                proxy=context['proxy'],
                max_priority=context['max_priority'],
            )
            return True
        except Exception:
            exceptions.handle(request)
            return False

