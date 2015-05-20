#!/usr/bin/env python2
"""
Copyright 2015 Hewlett-Packard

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
"""

import argparse
import os
import json
import re
import requests
import sys
import ConfigParser

possible_topdir = os.path.normpath(os.path.join(os.path.abspath(sys.argv[0]),
                                   os.pardir, os.pardir, os.pardir))
if os.path.exists(os.path.join(possible_topdir, 'freezer_api', '__init__.py')):
    sys.path.insert(0, possible_topdir)

from freezer_api.common.mappings import Mappings


class ElastichsearchEngine(object):
    def __init__(self, host_url, index):
        self.host_url = host_url
        self.index = index
        self.verbose = False

    def _print(self, message):
        if self.verbose:
            print(message)

    def mappings_match(self, mappings_data=None):
        if mappings_data is None:
            mappings_data = Mappings.get_mappings()
        url = '{0}/{1}/_mapping/'.format(self.host_url, self.index)
        self._print("Getting mappings: http GET {0}".format(url))
        r = requests.get(url)
        self._print("response: {0}".format(r))
        if r.status_code == 404:    # no index found
            return False
        if r.status_code != 200:
            raise Exception("ERROR {0}: {1}".format(r.status_code, r.text))
        current_mappings = json.loads(r.text)[str(self.index)]
        return mappings_data == current_mappings

    def delete_index(self):
        url = '{0}/{1}'.format(self.host_url, self.index)
        self._print("Removing Index: http DELETE {0}".format(url))
        r = requests.delete(url)
        self._print("response: {0}".format(r))
        if r.status_code == 200:
            print "Index deleted"
        else:
            print "Index removal error {0}: {1}".format(r.status_code, r.text)

    def put_mappings(self, mappings_data=None):
        if mappings_data is None:
            mappings_data = Mappings.get_mappings()
        url = '{0}/{1}'.format(self.host_url, self.index)
        self._print("Putting mappings: http PUT {0}\n"
                   "body contains mapping (omitted)".format(url))
        r = requests.put(url, data=json.dumps(mappings_data))
        self._print("response: {0}".format(r))
        if r.status_code == 200:
            print "Index mappings created"
        else:
            print 'Index mappings creation error {0}: {1}'.format(
                r.status_code, r.text)


def get_args():
    arg_parser = argparse.ArgumentParser()
    arg_parser.add_argument(
        'host', action='store', default=None, nargs='?',
        help='The DB host address[:port], default "localhost"')
    arg_parser.add_argument(
        '-p', '--port', action='store', type=int,
        help="The DB server port (default 9200)",
        dest='port', default=0)
    arg_parser.add_argument(
        '-i', '--index', action='store',
        help='The DB index (default "freezer")',
        dest='index')
    arg_parser.add_argument(
        '-y',  '--yes', action='store_true',
        help="Automatic confirmation to index removal",
        dest='yes', default=False)
    arg_parser.add_argument(
        '-v',  '--verbose', action='store_true',
        help="Verbose",
        dest='verbose', default=False)
    arg_parser.add_argument(
        '-k',  '--check', action='store_true',
        help="Only check the validity of the mappings",
        dest='check_only', default=False)
    arg_parser.add_argument(
        '-c', '--config-file', action='store',
        help='Config file with the db information',
        dest='config', default=None)

    return arg_parser.parse_args()


def find_config_file():
    config_file_path = '/etc/freezer-api.conf'
    if os.path.isfile(config_file_path):
        return config_file_path


def parse_config_file(fname):
    """
    Read host URL from config-file

    :param fname: config-file path
    :return: (host, port, db_index)
    """
    if not fname:
        return None, 0, None
    print "using config file {0}".format(fname)
    host, port, index = None, 0, None

    config = ConfigParser.ConfigParser()
    config.read(fname)
    try:
        endpoint = config.get('storage', 'endpoint')
        match = re.search(r'^http://([^:]+):([\d]+)$', endpoint)
        if match:
            host = match.group(1)
            port = int(match.group(2))
    except:
        pass
    try:
        index = config.get('storage', 'index')
    except:
        pass
    return host, int(port), index


def get_db_params(args):
    conf_fname = args.config or find_config_file()
    conf_host, conf_port, conf_db_index = parse_config_file(conf_fname)

    # host lookup
    #   1) host arg (before ':')
    #   2) config file provided
    #   3) 'localhost'
    host = args.host or conf_host or 'localhost'
    host = host.split(':')[0]

    # port lookup
    #   1) port arg
    #   2) host arg (after ':')
    #   3) config file provided
    #   4) 9200
    port = args.port or 0
    if not port:
        try:
            port = int(args.host.split(':')[1])
        except:
            pass
    if not port:
        port = conf_port or 9200

    host_url = 'http://{0}:{1}'.format(host, port)

    # index lookup
    # 1) index args
    # 2) config file
    db_index = args.index or conf_db_index or 'freezer'

    return host_url, db_index


def proceed(message):
    while True:
        selection = raw_input(message)
        if selection.upper() == 'Y':
            return True
        elif selection.upper() == 'N':
            return False


if __name__ == '__main__':
    args = get_args()

    host_url, index = get_db_params(args)

    es_manager = ElastichsearchEngine(host_url=host_url, index=index)
    es_manager.verbose = args.verbose

    if args.verbose:
        print "  db url: {0}".format(host_url)
        print "db index: {0}".format(index)

    mappings_data = Mappings.get_mappings()

    if es_manager.mappings_match(mappings_data):
        print "Mappings are OK, nothing to do"
        sys.exit(0)

    if args.check_only:
        print "Mappings are not OK"
        sys.exit(1)

    prompt_message = ('Ready to erase index at {0}/{1}\n'
                      'Proceed (y/n) ? '.format(host_url, index))
    if args.yes or proceed(prompt_message):
        es_manager.delete_index()
        es_manager.put_mappings(mappings_data)
