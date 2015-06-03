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

import falcon
from freezer_api.common import exceptions


class ConfigsCollectionResource(object):
    """
    Handler for endpoint: /v1/overview
    """

    def __init__(self, storage_driver):
        self.db = storage_driver

    def on_get(self, req, resp):
        user_id = req.get_header('X-User-ID') or ''
        offset = req.get_param('offset') or ''
        limit = req.get_param_as_int('limit') or 10
        search = req.context.get('doc', {})
        obj_list = self.db.get_overview(user_id=user_id, offset=offset,
                                        limit=limit, search=search)
        req.context['result'] = {'overview': obj_list}
