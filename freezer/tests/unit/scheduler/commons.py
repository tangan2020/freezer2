# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.

from freezer.scheduler import arguments
from oslo_config import cfg

CONF = cfg.CONF


def set_test_capabilities():
    CONF.supported_actions = ['backup']
    CONF.supported_modes = ['cindernative']
    CONF.supported_storages = ['swift']
    CONF.supported_engines = []


def set_default_capabilities():
    CONF.supported_actions = arguments.DEFAULT_SUPPORTED_ACTIONS
    CONF.supported_modes = arguments.DEFAULT_SUPPORTED_MODES
    CONF.supported_storages = arguments.DEFAULT_SUPPORTED_STORAGES
    CONF.supported_engines = arguments.DEFAULT_SUPPORTED_ENGINES
