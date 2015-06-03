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
from horizon import exceptions
from horizon import forms
from horizon import workflows

import horizon_web_ui.freezer_ui.api.api as freezer_api

LOG = logging.getLogger(__name__)


class ActionConfigurationAction(workflows.Action):

    action = forms.ChoiceField(
        help_text="Set the action to be taken",
        required=True)

    is_windows = forms.BooleanField(
        label=_("Job for Windows"),
        help_text="Is this job going to "
                  "execute on windows?",
        widget=forms.CheckboxInput(),
        required=False)

    original_name = forms.CharField(
        widget=forms.HiddenInput(),
        required=False)

    backup_name = forms.CharField(
        label=_("Job/Backup Name"),
        required=True)

    mode = forms.ChoiceField(
        help_text="Choose what you want to backup",
        required=True)

    mysql_conf = forms.CharField(
        label=_("MySQL Configuration file"),
        help_text="Set the MySQL configuration file where "
                  "freezer retrieve important information "
                  "as db_name, user, password, host, port. "
                  "Following is an example of config file: "
                  "# cat ~/.freezer/backup_mysql_conf "
                  "host     = <db-host>"
                  "user     = <mysqluser>"
                  "password = <mysqlpass>"
                  "port     = <db-port>",
        required=False)

    sql_server_conf = forms.CharField(
        label=_("SQL Server Configuration file"),
        help_text="Set the SQL Server configuration file"
                  " where freezer retrieve the sql server"
                  " instance. Following is an example of "
                  "config file:"
                  "  instance = <db-instance>",
        required=False)

    path_to_backup = forms.CharField(
        label=_("Source File/Directory"),
        help_text="The file or directory you want to back up.",
        required=True)

    upload = forms.BooleanField(
        label=_("Upload"),
        help_text="Upload to Swift the destination file passed "
                  "to the -d option. Default upload the data",
        widget=forms.CheckboxInput(),
        initial=True,
        required=False)

    container = forms.CharField(
        label=_("Swift Container Name"),
        required=True)

    use_snapshot = forms.BooleanField(
        label=_("Snapshot"),
        help_text="Use a LVM or Shadow Copy snapshot "
                  "to have point in time consistent backups",
        widget=forms.CheckboxInput(),
        initial=True,
        required=False)

    vssadmin = forms.BooleanField(
        label=_("vssadmin"),
        help_text="Create a backup using a snapshot on windows "
                  "using vssadmin. Options are: "
                  "True and False, default is True",
        widget=forms.CheckboxInput(),
        initial=True,
        required=False)

    lvm_auto_snap = forms.CharField(
        label=_("LVM auto snapshot"),
        help_text="Automatically guess the volume group and "
                  "volume name for given PATH.",
        required=False)

    lvm_srcvol = forms.CharField(
        label=_("Set the volume for snapshot"),
        help_text="Set the lvm volume you want to take a "
                  "snapshot from. Default no volume",
        required=False)

    lvm_snapname = forms.CharField(
        label=_("Set a snapshot name"),
        help_text="Set the lvm snapshot name to use. "
                  "If the snapshot name already exists, "
                  "the old one will be used a no new one "
                  "will be created. Default freezer_backup_snap.",
        required=False)

    lvm_snapsize = forms.CharField(
        label=_("Snapshot size"),
        help_text="Set the lvm snapshot size when creating "
                  "a new snapshot. Please add G for Gigabytes "
                  "or M for Megabytes, i.e. 500M or 8G. Default 5G.",
        required=False)

    lvm_dirmount = forms.CharField(
        label=_("Snapshot directory"),
        help_text="Set the directory you want to mount "
                  "the lvm snapshot to. Default not set",
        required=False)

    lvm_volgroup = forms.CharField(
        label=_("Volume group"),
        help_text="Specify the volume group of your logical volume."
                  "This is important to mount your snapshot volume."
                  "Default not set",
        required=False)

    get_object = forms.CharField(
        label=_("Get a single object"),
        help_text="The Object name you want to download on "
                  "the local file system.",
        required=False)

    dst_file = forms.CharField(
        label=_("Destination file"),
        help_text="The file name used to save the object "
                  "on your local disk and upload file in swift.",
        required=False)

    max_level = forms.CharField(
        label=_("max_level"),
        help_text="Set the backup level used with tar to implement"
                  " incremental backup. If a level 1 is specified "
                  "but no level 0 is already available, a level 0"
                  " will be done and subsequently backs to level 1."
                  " Default 0 (No Incremental)",
        required=False)

    always_level = forms.CharField(
        label=_("always_level"),
        help_text="Set backup maximum level used with tar to"
                  " implement incremental backup. If a level "
                  "3 is specified, the backup will be executed "
                  "from level 0 to level 3 and to that point "
                  "always a backup level 3 will be executed. "
                  "It will not restart from level 0. This option "
                  "has precedence over --max-backup-level. "
                  "Default False (Disabled)",
        required=False)

    restart_always_level = forms.CharField(
        label=_("restart_always_level"),
        help_text="Restart the backup from level 0 after n days. "
                  "Valid only if --always-level option if set. "
                  "If --always-level is used together with "
                  "--remove-older-then, there might be the "
                  "chance where the initial level 0 will be "
                  "removed Default False (Disabled)",
        required=False)

    remove_older_than = forms.CharField(
        label=_("remove_older_than"),
        help_text="Checks in the specified container for"
                  " object older than the specified days."
                  "If i.e. 30 is specified, it will remove"
                  " the remote object older than 30 days."
                  " Default False (Disabled) The option "
                  "--remove-older-then is deprecated and "
                  "will be removed soon",
        required=False)

    remove_from_date = forms.CharField(
        label=_("remove_from_date"),
        help_text="Checks the specified container and removes"
                  " objects older than the provided datetime"
                  " in the form YYYY-MM-DDThh:mm:ss "
                  "i.e. 1974-03-25T23:23:23. Make sure the "
                  "'T' is between date and time ",
        required=False)

    no_incremental = forms.CharField(
        label=_("no_incremental"),
        help_text="Disable incremental feature. By default"
                  " freezer build the meta data even for "
                  "level 0 backup. By setting this option "
                  "incremental meta data is not created at all."
                  " Default disabled",
        required=False)

    hostname = forms.CharField(
        label=_("hostname"),
        help_text="Set hostname to execute actions. If you are "
                  "executing freezer from one host but you want"
                  " to delete objects belonging to another host "
                  "then you can set this option that hostname and "
                  "execute appropriate actions. Default current "
                  "node hostname.",
        required=False)

    max_segment_size = forms.CharField(
        label=_("max_segment_size"),
        help_text="Set the maximum file chunk size in bytes"
                  " to upload to swift."
                  " Default 67108864 bytes (64MB)",
        initial=67108864,
        required=False)

    restore_abs_path = forms.CharField(
        label=_("Restore Absolute Path"),
        help_text="Set the absolute path where you"
                  " want your data restored.",
        required=False)

    restore_from_host = forms.CharField(
        label=_("Restore From Host"),
        help_text="Set the hostname used to identify the"
                  " data you want to restore from. "
                  "If you want to restore data in the same"
                  " host where the backup was executed just"
                  " type from your shell: '$ hostname' and"
                  " the output is the value that needs to"
                  " be passed to this option. Mandatory"
                  " with Restore",
        required=False)

    restore_from_date = forms.CharField(
        label=_("Restore From Date"),
        help_text="Set the absolute path where you want "
                  "your data restored.Please provide "
                  "datetime in format 'YYYY-MM-DDThh:mm:ss' "
                  "i.e. '1979-10-03T23:23:23'. Make sure the "
                  "'T' is between date and time",
        required=False)

    insecure = forms.BooleanField(
        label=_("insecure"),
        help_text="Allow to access swift servers without"
                  " checking SSL certs.",
        widget=forms.CheckboxInput(),
        required=False)

    os_auth_ver = forms.ChoiceField(
        label=_("OpenStack Authentication Version"),
        help_text="Swift auth version, could be 1, 2 or 3",
        required=False)

    dry_run = forms.BooleanField(
        label=_("dry_run"),
        help_text="Do everything except writing or "
                  "removing objects",
        widget=forms.CheckboxInput(),
        required=False)

    upload_limit = forms.CharField(
        label=_("Upload Limit"),
        help_text="Upload bandwidth limit in Bytes per sec."
                  " Can be invoked with dimensions "
                  "(10K, 120M, 10G).",
        initial='-1',
        required=False)

    volume_id = forms.CharField(
        label=_("volume_id"),
        help_text="Id of cinder volume for backup",
        required=False)

    instance_id = forms.CharField(
        label=_("instance_id"),
        help_text="Id of nova instance for backup",
        required=False)

    download_limit = forms.CharField(
        label=_("Download Limit"),
        help_text="Download bandwidth limit in Bytes per sec. "
                  "Can be invoked with dimensions"
                  " (10K, 120M, 10G).",
        initial='-1',
        required=False)

    optimize = forms.ChoiceField(
        choices=[('speed', _("Speed (tar)")),
                 ('bandwidth', "Bandwidth/Space (rsync)")],
        help_text="",
        label='Optimize for...',
        required=False)

    compression = forms.ChoiceField(
        choices=[('gzip', _("Minimum Compression (GZip/Zip/Zlib)"))],
                 # ('bzip', _("Medium Compression (BZip2")),
                 # ('xz', _("Maximum Compression (XZ)"))],
        help_text="",
        label='Compression Level',
        required=False)

    encryption_password = forms.CharField(
        label=_("Encryption Password"),  # encryption key
        widget=forms.PasswordInput(),
        help_text="",
        required=False)

    exclude = forms.CharField(
        label=_("Exclude Files"),
        help_text="Exclude files, given as a PATTERN.Ex:"
                  " '*.log, *.pyc' will exclude any "
                  "file with name ending with .log. "
                  "Default no exclude",
        widget=forms.widgets.Textarea(),
        required=False)
    log_file = forms.CharField(
        label=_("Log File Path"),
        help_text="Set log file. By default logs to "
                  "/var/log/freezer.log If that file "
                  "is not writable, freezer tries to "
                  "log to ~/.freezer/freezer.log",
        required=False)

    proxy = forms.CharField(
        label=_("Proxy URL"),
        help_text="Enforce proxy that alters system "
                  "HTTP_PROXY and HTTPS_PROXY",
        widget=forms.URLInput(),
        required=False)

    dereference_symlink = forms.BooleanField(
        label=_("Follow Symlinks"),
        help_text="Follow hard and soft links and archive "
                  "and dump the files they refer to. "
                  "Default False",
        widget=forms.CheckboxInput(),
        required=False)

    max_priority = forms.BooleanField(
        label=_("Max Priority"),
        help_text="Set the cpu process to the "
                  "highest priority (i.e. -20 "
                  "on Linux) and real-time for "
                  "I/O. The process priority "
                  "will be set only if nice and "
                  "ionice are installed Default "
                  "disabled. Use with caution.",
        widget=forms.CheckboxInput(),
        required=False)

    quiet = forms.BooleanField(
        label=_("Quiet"),
        help_text="Suppress error messages",
        widget=forms.CheckboxInput(),
        required=False)

    def populate_mode_choices(self, request, context):
        return [
            ('fs', _("File system")),
            ('mongo', _("MongoDB")),
            ('mysql', _("MySQL")),
            ('mssql', _("Microsoft SQL Server")),
        ]

    def populate_os_auth_ver_choices(self, request, context):
        return [
            ('2', _("v2")),
            ('1', _("v1")),
            ('3', _("v3")),
        ]

    def __init__(self, request, context, *args, **kwargs):
        self.request = request
        self.context = context
        super(ActionConfigurationAction, self).__init__(
            request, context, *args, **kwargs)

        action_type_choices = [
            ('', _("Select an action")),
            ('backup', _("Backup")),
            ('restore', _("Restore")),
            ('admin', _("Admin")),
            ('info', _("Info"))
        ]

        self.fields['action'].choices = action_type_choices

    class Meta(object):
        name = _("Settings")
        help_text_template = "freezer_ui/configurations" \
                             "/_action.html"


class ActionConfiguration(workflows.Step):
    action_class = ActionConfigurationAction
    contributes = ('mode',
                   'backup_name',
                   'container',
                   'path_to_backup',
                   'original_name')


class OptionsConfigurationAction(workflows.Action):
    levels = forms.IntegerField(
        label=_("Number of incremental backups"),
        initial=0,
        min_value=0,
        required=False,
        help_text="Set the backup level used with tar"
        " to implement incremental backup. "
        "If a level 1 is specified but no "
        "level 0 is already available, a "
        "level 0 will be done and "
        "subsequently backs to level 1. "
        "Default 0 (No Incremental)")

        # TODO: if levels == 0 create a max_level option

    '''
    optimize = forms.ChoiceField(
        choices=[('speed', _("Speed (tar)")),
                 ('bandwidth', "Bandwidth/Space (rsync)")],
        help_text="",
        label='Optimize for...',
        required=False)

    compression = forms.ChoiceField(
        choices=[('gzip', _("Minimum Compression (GZip/Zip/Zlib)"))],
                 # ('bzip', _("Medium Compression (BZip2")),
                 # ('xz', _("Maximum Compression (XZ)"))],
        help_text="",
        label='Compression Level',
        required=False)

    encryption_password = forms.CharField(
        label=_("Encryption Password"),  # encryption key
        widget=forms.PasswordInput(),
        help_text="",
        required=False)
    '''

    class Meta(object):
        name = _("Options")


class OptionsConfiguration(workflows.Step):
    action_class = OptionsConfigurationAction
    contributes = ('levels',
                   'optimize',
                   'compression',
                   'encryption_password',)


class ClientsConfigurationAction(workflows.MembershipAction):
    def __init__(self, request, *args, **kwargs):
        super(ClientsConfigurationAction, self).__init__(request,
                                                         *args,
                                                         **kwargs)

        err_msg_configured = 'Unable to retrieve list of configured clients.'
        err_msg_all = 'Unable to retrieve list of clients.'

        default_role_field_name = self.get_default_role_field_name()
        self.fields[default_role_field_name] = forms.CharField(required=False)
        self.fields[default_role_field_name].initial = 'member'

        field_name = self.get_member_field_name('member')
        self.fields[field_name] = forms.MultipleChoiceField(required=False)

        all_clients = []
        try:
            all_clients = freezer_api.client_list(request)
        except Exception:
            exceptions.handle(request, err_msg_all)

        clients = [(c.client_id, c.name) for c in all_clients]

        self.fields[field_name].choices = clients

        if request.method == 'POST':
            return

        initial_clients = []
        try:
            original_name = args[0].get('original_name', None)
            if original_name:
                configured_clients = \
                    freezer_api.clients_in_config(request, original_name)
                initial_clients = [client.id for client in configured_clients]
        except Exception:
            exceptions.handle(request, err_msg_configured)

        self.fields[field_name].initial = initial_clients

    class Meta(object):
        name = _("Clients")
        slug = "configure_clients"


class ClientsConfiguration(workflows.UpdateMembersStep):
    action_class = ClientsConfigurationAction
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
        return context


class SchedulingConfigurationAction(workflows.Action):
    start_datetime = forms.CharField(
        label=_("Start Date and Time"),
        required=False,
        help_text=_("Set a start date and time for backups with iso format "
                    "YYYY-MM-DD HH:MM"))

    continuous = forms.BooleanField(
        label=_("Continuous"),
        help_text="The action execute again and again",
        widget=forms.CheckboxInput(),
        required=False)

    interval = forms.CharField(
        label=_("Interval"),
        required=False,
        help_text=_("Repeat this configuration in a minutes interval."))

    class Meta(object):
        name = _("Scheduling")
        help_text_template = "freezer_ui/configurations" \
                             "/_scheduling.html"


class SchedulingConfiguration(workflows.Step):
    action_class = SchedulingConfigurationAction
    contributes = ('start_datetime',
                   'interval',
                   'continuous')


class AdvancedConfigurationAction(workflows.Action):
    '''
    exclude = forms.CharField(
        label=_("Exclude Files"),
        help_text="Exclude files, given as a PATTERN.Ex:"
                  " '*.log, *.pyc' will exclude any "
                  "file with name ending with .log. "
                  "Default no exclude",
        widget=forms.widgets.Textarea(),
        required=False)
    log_file = forms.CharField(
        label=_("Log File Path"),
        help_text="Set log file. By default logs to "
                  "/var/log/freezer.log If that file "
                  "is not writable, freezer tries to "
                  "log to ~/.freezer/freezer.log",
        required=False)

    proxy = forms.CharField(
        label=_("Proxy URL"),
        help_text="Enforce proxy that alters system "
                  "HTTP_PROXY and HTTPS_PROXY",
        widget=forms.URLInput(),
        required=False)

    max_priority = forms.BooleanField(
        label=_("Max Priority"),
        help_text="Set the cpu process to the "
                  "highest priority (i.e. -20 "
                  "on Linux) and real-time for "
                  "I/O. The process priority "
                  "will be set only if nice and "
                  "ionice are installed Default "
                  "disabled. Use with caution.",
        widget=forms.CheckboxInput(),
        required=False)

    quiet = forms.BooleanField(
        label=_("Quiet"),
        help_text="Suppress error messages",
        widget=forms.CheckboxInput(),
        required=False)
    '''

    class Meta(object):
        name = _("Advanced")


class AdvancedConfiguration(workflows.Step):
    action_class = AdvancedConfigurationAction
    contributes = ('exclude',
                   'log_file',
                   'proxy',
                   'max_priority')


class SnapshotConfigurationAction(workflows.Action):

    class Meta(object):
        name = _("Snapshot")


class SnapshotConfiguration(workflows.Step):
    action_class = SnapshotConfigurationAction
    contributes = ()


class CredentialsConfigurationAction(workflows.Action):

    class Meta(object):
        name = _("Credentials")


class CredentialsConfiguration(workflows.Step):
    action_class = CredentialsConfigurationAction
    contributes = ()


class ConfigureBackups(workflows.Workflow):
    slug = "job"
    name = _("Job")
    finalize_button_name = _("Save")
    success_message = _('Job file saved correctly.')
    failure_message = _('Unable to save job file.')
    success_url = "horizon:freezer_ui:configurations:index"

    default_steps = (ActionConfiguration,
                     # OptionsConfiguration,
                     ClientsConfiguration,
                     SchedulingConfiguration,
                     # SnapshotConfiguration,  # snapshot could be included in options
                     # CredentialsConfiguration,  # should we handle this?
                     # AdvancedConfiguration
                     )

    @sensitive_variables('encryption_password',
                         'confirm_encryption_password')
    def handle(self, request, context):
        try:
            if context['original_name'] == '':
                freezer_api.configuration_create(
                    request,
                    backup_name=context['backup_name'],
                    container=context['container'],
                    path_to_backup=context['path_to_backup'],
                    levels=context['levels'],  # if empty save 0 not null
                    optimize=context['optimize'],
                    compression=context['compression'],
                    encryption_password=context['encryption_password'],
                    clients=context['clients'],  # save the name of the client
                    start_datetime=context['start_datetime'],
                    interval=context['interval'],
                    continuous=context['continuous'],
                    exclude=context['exclude'],
                    log_file=context['log_file'],
                    proxy=context['proxy'],
                    max_priority=context['max_priority'],
                )
            else:
                freezer_api.configuration_update(
                    request,
                    config_id=context['original_name'],
                    backup_name=context['backup_name'],
                    container=context['container'],
                    path_to_backup=context['path_to_backup'],
                    levels=context['levels'],  # if empty save 0 not null
                    optimize=context['optimize'],
                    compression=context['compression'],
                    encryption_password=context['encryption_password'],
                    clients=context['clients'],  # save the name of the client
                    start_datetime=context['start_datetime'],
                    interval=context['interval'],
                    continuous=context['continuous'],
                    exclude=context['exclude'],
                    log_file=context['log_file'],
                    proxy=context['proxy'],
                    max_priority=context['max_priority'],
                )
            return True
        except Exception:
            exceptions.handle(request)
            return False
