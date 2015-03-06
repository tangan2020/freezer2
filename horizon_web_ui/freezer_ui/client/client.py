# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#  WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#  License for the specific language governing permissions and limitations
#  under the License.

"""Freezer client functionality. I expect that this will eventually move into a
 separate freezer_ui-client package
"""

import json
import logging
import urlparse

import requests

LOG = logging.getLogger(__name__)


class Client(object):
    """The client class for accessing the freezer_ui api functionality.

    Attributes:
        - config    An instance of ConfigManager for managing configuration
                    data
    """

    def __init__(self, token=None, user=None, password=None, endpoint=None):
        # user and password are currently unused will be necessary for a CLI

        self.config = ConfigManager(endpoint, token)
        self.instance = InstanceManager(endpoint, token)


class BaseManager(object):
    def __init__(self, base_url, token):
        self.url = urlparse.urljoin(base_url, self.postfix)
        self.token = token


class InstanceManager(BaseManager):
    postfix = 'instances/'

    def metadata(self, instance_id):
        header = {'x-Auth-Token': self.token}
        r = requests.get(urlparse.urljoin(self.url, instance_id),
                         headers=header, data={})

        return json.loads(r.text)


class ConfigManager(object):
    def __init__(self, base_url, token):
        self.url = base_url + '/config'
        self.token = token

    def create(self, data):
        """Creates a new configuration for a specific instance or updates an
        existing one.

        :param data: A dict containing the configuration data. It must containa
                     the 'instance_id' that defines which VM gets configured.
        """
        if 'instance_id' not in data:
            raise ValueError(
                'instance_id not present in data: {}'.format(data))

        json_data = json.dumps(data)

        LOG.debug("Send configuration: {} to api".format(json_data))

        header = {'x-Auth-Token': self.token}
        requests.post(self.url, data=json_data, headers=header)
