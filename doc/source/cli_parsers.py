#    Licensed under the Apache License, Version 2.0 (the "License"); you may
#    not use this file except in compliance with the License. You may obtain
#    a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
#    Unless required by applicable law or agreed to in writing, software
#    distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#    WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#    License for the specific language governing permissions and limitations
#    under the License.

from oslo_config import cfg
from oslo_log import log
from freezer.common import config as agent_config
from freezer.scheduler import arguments as scheduler_args

def get_agent_parser():
    """Builds the argparse parser for freezer-agent"""
    # Create a fresh ConfigOpts instance to avoid side effects
    conf = cfg.ConfigOpts()
    # Use the existing list_opts logic to register everything
    for group, opts in agent_config.list_opts():
        conf.register_cli_opts(opts, group=group)
    # Include standard oslo.log CLI flags
    log.register_options(conf)
    # Initializing with empty list builds the internal argparse parser
    conf([], project='freezer')
    return conf._oparser

def get_scheduler_parser():
    """Builds the argparse parser for freezer-scheduler"""
    conf = cfg.ConfigOpts()
    for group, opts in scheduler_args.list_opts():
        conf.register_cli_opts(opts, group=group)
    # Re-register the positional action argument defined in main()
    choices = ['start', 'stop', 'restart', 'status', 'reload']
    conf.register_cli_opts([cfg.StrOpt('action', choices=choices, positional=True)])
    log.register_options(conf)
    # Provide a dummy action to satisfy the required positional argument check
    conf(['status'], project='freezer-scheduler')
    return conf._oparser
