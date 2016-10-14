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
import time

from freezer.engine import engine
from freezer.openstack import osclients
from freezer.utils import utils

CONF = cfg.CONF
LOG = log.getLogger(__name__)


class OpenstackEngine(engine.BackupEngine):

    def __init__(self, compression, symlinks, exclude, storage,
                 max_segment_size, encrypt_key=None, dry_run=False):
        self.compression = compression
        self.symlinks = symlinks
        self.exclude = exclude
        self.storage = storage
        self.max_segment_size = max_segment_size
        self.encrypt_key = encrypt_key
        self.dry_run = dry_run
        # Openstack client
        self.client = None
        # metadata dict
        self.meta = {}
        self.app = None
        self.init()
        super(OpenstackEngine, self).__init__(storage=storage)

    def init(self):
        self.client = osclients.get_client_manager(CONF)
        if CONF.cinder_vol_id:
            self.app = CinderBackup(self.client, CONF.cinder_vol_id)
        elif CONF.cindernative_vol_id or CONF.cindernative_backup_id:
            vol_id = CONF.cindernative_vol_id or CONF.cindernative_backup_id
            self.app = CinderNativeBackup(self.client, vol_id)
        elif CONF.nova_inst_id:
            self.app = NovaBackup(self.client, CONF.nova_inst_id)
        LOG.info('Openstack Engine initialized.')

    def metadata(self):
        self.meta['name'] = self.name
        self.meta['compression'] = self.compression
        self.meta['encryption'] = self.encrypt_key
        return self.meta

    def backup_data(self, backup_resource, manifest_path):
        self.create_meta(manifest_path)
        stream = self.app.backup()
        for chunk in stream:
            yield chunk
        self.app.clean()

    def create_meta(self, meta_path):
        with open(meta_path, 'w') as meta_file:
            meta = osclients.OpenstackOpts.create_from_env().get_opts_dicts()
            meta['password'] = '******'
            meta_file.write(
                json.dumps(
                    meta
                )
            )

    @property
    def name(self):
        return "openstack"

    def restore_level(self, restore_resource, read_pipe, backup, overwrite,
                      except_queue):
        metadata = backup.metadata()
        print (metadata)
        self.app.restore(nova_network=restore_resource,
                         restore_from_timestamp='')
        pass


class NovaBackup(object):
    def __init__(self, osclient, resource_id):
        self.instance_id = resource_id
        self.client = osclient
        self.image_id = None

    def backup(self):
        """
        Implement nova backup
        :return:
        """
        instance_id = self.instance_id
        client_manager = self.client
        nova = self.client.get_nova()
        instance = nova.servers.get(self.instance_id)
        glance = client_manager.get_glance()

        if instance.__dict__['OS-EXT-STS:task_state']:
            time.sleep(5)
            instance = nova.servers.get(instance)

        self.image_id = nova.servers.create_image(
            instance, "snapshot_of_{0}".format(instance_id))

        image = glance.images.get(self.image_id)
        while image.status != 'active':
            time.sleep(5)
            try:
                image = glance.images.get(self.image_id)
            except Exception as e:
                LOG.error(e)

        stream = client_manager.download_image(image)
        return stream

    def clean(self):
        # self.storage.add_stream(stream, package, headers)
        LOG.info("Deleting temporary image {0}".format(self.image_id))
        glance = self.client.get_glance()
        glance.images.delete(self.image_id)

    def restore(self, nova_network, restore_from_timestamp):
        """
        :param restore_from_timestamp:
        :type restore_from_timestamp: int
        :param nova_network: id of network
        :return:
        """
        nova = self.client.get_nova()
        network_list = nova.networks.findall()
        if len(network_list) > 1 and (nova_network is None):
            raise Exception("The parameter --nova-restore-network is required")
        get_nova_network = nova.networks.get(nova_network)
        if nova_network and (get_nova_network not in network_list):
            raise Exception("The network %s is invalid" % nova_network)
        (info, image) = self._create_image(self.instance_id,
                                           restore_from_timestamp)
        flavor = nova.flavors.get(info['x-object-meta-flavor-id'])
        LOG.info("Creating an instance")
        instance = None
        if nova_network is None:
            instance = nova.servers.create(info['x-object-meta-name'], image,
                                           flavor)
        else:
            instance = nova.servers.create(info['x-object-meta-name'], image,
                                           flavor,
                                           nics=[{'net-id': nova_network}])
        # loop and wait till the server is up then remove the image
        # let's wait 100 second
        LOG.info('Delete instance image from glance {0}'.format(image))
        for i in range(0, 360):
            time.sleep(10)
            instance = nova.servers.get(instance)
            if not instance.__dict__['OS-EXT-STS:task_state']:
                glance = self.client.create_glance()
                glance.images.delete(image.id)
                return

    def _create_image(self, path, restore_from_timestamp):
        """
        :param path:
        :param restore_from_timestamp:
        :type restore_from_timestamp: int
        :return:
        """
        swift = self.client.get_swift()
        glance = self.client.get_glance()
        backup = self._get_backups(path, restore_from_timestamp)
        path = "{0}_segments/{1}/{2}".format(self.container, path, backup)

        stream = swift.get_object(self.container, "%s/%s" % (path, backup),
                                  resp_chunk_size=10000000)
        length = int(stream[0]["x-object-meta-length"])
        LOG.info("Creation glance image")
        image = glance.images.create(
            container_format="bare", disk_format="raw")
        glance.images.upload(image.id,
                             utils.ReSizeStream(stream[1], length, 1))
        return stream[0], image


class CinderBackup(object):
    def __init__(self, osclient, resource_id):
        self.instance_id = resource_id
        self.client = osclient
        self.image_id = None

    def backup(self):
        """
        Implement nova backup
        :return:
        """
        instance_id = self.instance_id
        client_manager = self.client
        nova = self.client.get_nova()
        instance = nova.servers.get(self.instance_id)
        glance = client_manager.get_glance()

        if instance.__dict__['OS-EXT-STS:task_state']:
            time.sleep(5)
            instance = nova.servers.get(instance)

        self.image_id = nova.servers.create_image(
            instance, "snapshot_of_{0}".format(instance_id))

        image = glance.images.get(self.image_id)
        while image.status != 'active':
            time.sleep(5)
            try:
                image = glance.images.get(self.image_id)
            except Exception as e:
                LOG.error(e)

        stream = client_manager.download_image(image)
        return stream
        # package = "{0}/{1}".format(instance_id,
        #                           utils.DateTime.now().timestamp)
        # LOG.info("Uploading image to swift")
        # headers = {"x-object-meta-name": instance.name,
        #           "x-object-meta-flavor-id": str(instance.flavor.get('id'))}
        return stream

    def clean(self):
        # self.storage.add_stream(stream, package, headers)
        LOG.info("Deleting temporary image {0}".format(self.image_id))
        glance = self.client.get_glance()
        glance.images.delete(self.image_id)


class CinderNativeBackup(object):
    def __init__(self, osclient, resource_id):
        self.instance_id = resource_id
        self.client = osclient
        self.image_id = None

    def backup(self):
        """
        Implement nova backup
        :return:
        """
        instance_id = self.instance_id
        client_manager = self.client
        nova = self.client.get_nova()
        instance = nova.servers.get(self.instance_id)
        glance = client_manager.get_glance()

        if instance.__dict__['OS-EXT-STS:task_state']:
            time.sleep(5)
            instance = nova.servers.get(instance)

        self.image_id = nova.servers.create_image(
            instance, "snapshot_of_{0}".format(instance_id))

        image = glance.images.get(self.image_id)
        while image.status != 'active':
            time.sleep(5)
            try:
                image = glance.images.get(self.image_id)
            except Exception as e:
                LOG.error(e)

        stream = client_manager.download_image(image)
        return stream
        # package = "{0}/{1}".format(instance_id,
        #                            utils.DateTime.now().timestamp)
        # LOG.info("Uploading image to swift")
        # headers = {"x-object-meta-name": instance.name,
        #           "x-object-meta-flavor-id": str(instance.flavor.get('id'))}
        return stream

    def clean(self):
        # self.storage.add_stream(stream, package, headers)
        LOG.info("Deleting temporary image {0}".format(self.image_id))
        glance = self.client.get_glance()
        glance.images.delete(self.image_id)
