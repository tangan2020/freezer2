"""
(c) Copyright 2016 Hewlett-Packard Development Enterprise, L.P.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

"""
import json
from oslo_config import cfg
from oslo_log import log

from freezer.openstack import osclients
from freezer.utils import config
from freezer.utils import utils

CONF = cfg.CONF
LOG = log.getLogger(__name__)


def parse_osrc(file_name):
    with open(file_name, 'r') as osrc_file:
        return config.osrc_parse(osrc_file.read())


def get_client_manager(backup_args):
    if "osrc" in backup_args:
        options = osclients.OpenstackOpts.create_from_dict(
            parse_osrc(backup_args['osrc']))
    else:
        options = osclients.OpenstackOpts.create_from_env().get_opts_dicts()

    client_manager = osclients.OSClientManager(
        auth_url=options.pop('auth_url', None),
        auth_method=options.pop('auth_method', 'password'),
        dry_run=backup_args.get('dry_run', None),
        **options
    )
    return client_manager


def _create_image(self, path, restore_from_timestamp):
    """
    :param path:
    :param restore_from_timestamp:
    :type restore_from_timestamp: int
    :return:
    """
    swift = self.client_manager.get_swift()
    backup = self._get_backups(path, restore_from_timestamp)
    if self.storage.type == 'swift':
        path = "{0}_segments/{1}/{2}".format(self.container, path, backup)
        stream = swift.get_object(self.container,
                                  "{}/{}".format(path, backup),
                                  resp_chunk_size=10000000)
        length = int(stream[0]["x-object-meta-length"])
        data = utils.ReSizeStream(stream[1], length, 1)
        info = stream[0]
        image = self.client_manager.create_image(
        name="restore_{}".format(path),
            container_format="bare",
            disk_format="raw",
            data=data)
        return info, image
    elif self.storage.type == 'local':
        image_file = "{0}/{1}/{2}/{3}".format(self.container, path,
                                              backup, path)
        metadata_file = "{0}/{1}/{2}/metadata".format(self.container,
                                                      path, backup)
        try:
            data = open(image_file, 'rb')
        except Exception:
            msg = "Failed to open image file {}".format(image_file)
            LOG.error(msg)
            raise BaseException(msg)
        info = json.load(file(metadata_file))
        image = self.client_manager.create_image(
            name="restore_{}".format(path),
            container_format="bare",
            disk_format="raw",
            data=data)
        return info, image
    elif self.storage.type == 'ssh':
        image_file = "{0}/{1}/{2}/{3}".format(self.container, path,
                                              backup, path)
        metadata_file = "{0}/{1}/{2}/metadata".format(self.container,
                                                      path, backup)
        try:
            data = self.storage.open(image_file, 'rb')
        except Exception:
            msg = "Failed to open remote image file {}".format(image_file)
            LOG.error(msg)
            raise BaseException(msg)
        info = json.loads(self.storage.read_metadata_file(metadata_file))
        image = self.client_manager.create_image(
            name="restore_{}".format(path),
            container_format="bare",
            disk_format="raw",
            data=data)
        return info, image
    else:
        return {}
