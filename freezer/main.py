"""
Copyright 2014 Hewlett-Packard

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

This product includes cryptographic software written by Eric Young
(eay@cryptsoft.com). This product includes software written by Tim
Hudson (tjh@cryptsoft.com).
========================================================================

Freezer main execution function
"""

from freezer import job
from freezer.arguments import backup_arguments
from freezer.utils import create_dir
import os
import subprocess
import logging
import sys


# Initialize backup options
(backup_args, arg_parse) = backup_arguments()


def configure_log_file_using_defaults():
    """ Configure log file for freezer """

    dry_run_message = ''
    if backup_args.dry_run:
        dry_run_message = '[DRY_RUN] '

    def configure_logging(file_name):
        expanded_file_name = os.path.expanduser(file_name)
        expanded_dir_name = os.path.dirname(expanded_file_name)
        create_dir(expanded_dir_name, do_log=False)
        logging.basicConfig(
            filename=expanded_file_name,
            level=logging.INFO,
            format=('%(asctime)s %(name)s %(levelname)s {0}%(message)s'.
                    format(dry_run_message)))
        return expanded_file_name

    if backup_args.log_file:
        return configure_logging(backup_args.log_file)

    for file_name in ['/var/log/freezer.log', '~/.freezer/freezer.log']:
        try:
            return configure_logging(file_name)
        except IOError:
            pass

    raise Exception("Unable to write to log file")


def set_max_process_priority():
    """ Set freezer in max priority on the os """
    # children processes inherit niceness from father
    try:
        logging.warning(
            '[*] Setting freezer execution with high CPU and I/O priority')
        PID = os.getpid()
        # Set cpu priority
        os.nice(-19)
        # Set I/O Priority to Real Time class with level 0
        subprocess.call(
            [u'{0}'.format(backup_args.ionice),
                u'-c', u'1', u'-n', u'0', u'-t', u'-p', u'{0}'.format(PID)])
    except Exception as priority_error:
        logging.warning('[*] Priority: {0}'.format(priority_error))


def fail(exit_code, e, do_log=True):
    """ Catch the exceptions and write it to log """
    msg = '[*] Critical Error: {0}\n'.format(e)
    if not backup_args.quiet:
        sys.stderr.write(msg)
    if do_log:
        logging.critical(msg)
    sys.exit(exit_code)


def freezer_main():
    """Freezer main loop for job execution.
    """

    if backup_args.version:
        print "freezer version {0}".format(backup_args.__version__)
        sys.exit(1)

    try:
        log_file_name = configure_log_file_using_defaults()
    except Exception as err:
        fail(1, err, do_log=False)

    if not backup_args.quiet:
        print 'log file at {0}'.format(log_file_name)

    if backup_args.max_priority:
        set_max_process_priority()

    freezer_job = job.create_job(backup_args)
    freezer_job.execute()

<<<<<<< HEAD
    return
=======
    # Computing execution start datetime and Timestamp
    (time_stamp, today_start) = utils.start_time()
    # Add timestamp to the arguments namespace
    backup_args.__dict__['time_stamp'] = time_stamp

    # Initialize the swift connector and store it in the same dict passed
    # as argument under the dict.sw_connector namespace. This is helpful
    # so the swift client object doesn't need to be initialized every time
    backup_args = swift.get_client(backup_args)

    # Get the list of the containers
    backup_args = swift.get_containers_list(backup_args)
    if backup_args.action == 'info' or backup_args.list_container or \
            backup_args.list_objects:
        if backup_args.list_container:
            swift.show_containers(backup_args)
        elif backup_args.list_objects:
            containers = swift.check_container_existance(backup_args)
            if containers['main_container'] is not True:
                logging.critical(
                    '[*] Container {0} not available'.format(
                        backup_args.container))
                return False
            backup_args = swift.get_container_content(backup_args)
            swift.show_objects(backup_args)
        else:
            logging.warning(
                '[*] No retrieving info options were set. Exiting.')
            utils.elapsed_time(today_start)
            return False
        utils.elapsed_time(today_start)
        return True

    elif backup_args.action == 'restore':
        logging.info('[*] Executing FS restore...')

        # Check if the provided container already exists in swift.
        containers = swift.check_container_existance(backup_args)
        if containers['main_container'] is not True:
            raise ValueError('Container: {0} not found. Please provide an '
                             'existing container.'
                             .format(backup_args.container))

        # Get the object list of the remote containers and store it in the
        # same dict passes as argument under the dict.remote_obj_list namespace
        backup_args = swift.get_container_content(backup_args)
        restore.restore_fs(backup_args)

    elif backup_args.action == 'backup':
        # Check if the provided container already exists in swift.
        containers = swift.check_container_existance(backup_args)
        print "CONTAINERS: {0}".format(containers)
        if containers['main_container'] is not True:
            swift.create_containers(backup_args)

        if backup_args.no_incremental:
            if backup_args.max_backup_level or \
               backup_args.always_backup_level:
                raise Exception(
                    'no-incremental option not compatible '
                    'with backup level options')
            manifest_meta_dict = {}
        else:
            # Get the object list of the remote containers and store it in
            # backup_args.remote_obj_list
            backup_args = swift.get_container_content(backup_args)

            # Check if a backup exist in swift with same name. If not, set
            # backup level to 0
            manifest_meta_dict =\
                utils.check_backup_and_tar_meta_existence(backup_args)

        (backup_args, manifest_meta_dict) = utils.set_backup_level(
            backup_args, manifest_meta_dict)

        backup_args.manifest_meta_dict = manifest_meta_dict

        if backup_args.mode == 'fs':
            backup.backup_mode_fs(
                backup_args, time_stamp, manifest_meta_dict)
        elif backup_args.mode == 'mongo':
            backup.backup_mode_mongo(
                backup_args, time_stamp, manifest_meta_dict)
        elif backup_args.mode == 'mysql':
            backup.backup_mode_mysql(
                backup_args, time_stamp, manifest_meta_dict)
        else:
            raise ValueError('Please provide a valid backup mode')

    # Admin tasks code should go here, before moving it on a dedicated module
    elif backup_args.action == 'admin':
        # Remove backups older if set.
        backup_args = swift.get_container_content(backup_args)
        swift.remove_obj_older_than(backup_args)

    # Compute elapsed time
    utils.elapsed_time(today_start)
>>>>>>> c604bb6... Support for rsync block based backups
