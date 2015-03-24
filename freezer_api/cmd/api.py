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
"""

import logging
import os
import sys
from wsgiref import simple_server
import falcon
from keystonemiddleware import auth_token

possible_topdir = os.path.normpath(os.path.join(os.path.abspath(sys.argv[0]),
                                   os.pardir, os.pardir, os.pardir))
if os.path.exists(os.path.join(possible_topdir, 'freezer', '__init__.py')):
    sys.path.insert(0, possible_topdir)

from freezer_api.common import config, log
from freezer_api.api import v1
from freezer_api.api import versions
from freezer_api.api.common import middleware
from freezer_api.storage.driver import StorageEngine, StorageError


config.parse_args(default_config_files=['../etc/freezer-api.conf'])
log.setup()
logging.info("freezer API starting")


app = falcon.API(middleware=[middleware.JSONTranslator()])  # AuthMiddleware()


db = StorageEngine()
# handler for StorageError exceptions eventually raised by responders
app.add_error_handler(StorageError, StorageError.handle)

endpoint_catalog = [
    ('/v1', v1.public_endpoints(db)),
    ('/', [('', versions.Resource())])
]

for version_path, endpoints in endpoint_catalog:
    for route, resource in endpoints:
        app.add_route(version_path+route, resource)


if 'keystone_authtoken' in config.CONF:
    logging.info("enabling keystone authentication")
    app = auth_token.AuthProtocol(app, {})
else:
    logging.info("keystone authentication disabled")


if __name__ == '__main__':
    # uwsgi --http :9090 --need-app --master --module api:app
    ip, port = '127.0.0.1', 9090
    httpd = simple_server.make_server(ip, port, app)
    print 'Server listening on {0}:{1}'.format(ip, port)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print "\nThanks, Bye"
        sys.exit(0)
