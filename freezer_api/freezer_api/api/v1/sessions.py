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

import falcon
from freezer_api.common import exceptions
import uuid

class SessionsCollectionResource(object):
    """
    Handler for endpoint: /v1/sessions
    """
    def __init__(self, storage_driver):
        self.db = storage_driver

    def on_get(self, req, resp):
        # GET /v1/sessions(?limit,offset)     Lists sessions
        user_id = req.get_header('X-User-ID')
        offset = req.get_param_as_int('offset') or 0
        limit = req.get_param_as_int('limit') or 10
        search = req.context.get('doc', {})
        obj_list = self.db.search_session(user_id=user_id, offset=offset,
                                         limit=limit, search=search)
        req.context['result'] = {'sessions': obj_list}

    def on_post(self, req, resp):
        # POST /v1/sessions    Creates session entry
        try:
            doc = req.context['doc']
        except KeyError:
            raise exceptions.BadDataFormat(
                message='Missing request body')

        user_id = req.get_header('X-User-ID')
        session_id = self.db.add_session(user_id=user_id, doc=doc)
        resp.status = falcon.HTTP_201
        req.context['result'] = {'session_id': session_id}


class SessionsResource(object):
    """
    Handler for endpoint: /v1/sessions/{session_id}
    """

    def __init__(self, storage_driver):
        self.db = storage_driver

    def on_get(self, req, resp, session_id):
        # GET /v1/sessions/{session_id}     retrieves the specified session
        # search in body
        user_id = req.get_header('X-User-ID') or ''
        obj = self.db.get_session(user_id=user_id, session_id=session_id)
        if obj:
            req.context['result'] = obj
        else:
            resp.status = falcon.HTTP_404

    def on_delete(self, req, resp, session_id):
        # DELETE /v1/sessions/{session_id}     Deletes the specified session
        user_id = req.get_header('X-User-ID')
        self.db.delete_session(user_id=user_id, session_id=session_id)
        req.context['result'] = {'session_id': session_id}
        resp.status = falcon.HTTP_204

    def on_patch(self, req, resp, session_id):
        # PATCH /v1/sessions/{session_id}     updates the specified session
        user_id = req.get_header('X-User-ID') or ''
        doc = req.context.get('doc', {})
        new_version = self.db.update_session(user_id=user_id,
                                             session_id=session_id,
                                             patch_doc=doc)
        req.context['result'] = {'session_id': session_id,
                                 'version': new_version}

    def on_post(self, req, resp, session_id):
        # PUT /v1/sessions/{session_id}     creates/replaces the specified session
        user_id = req.get_header('X-User-ID') or ''
        doc = req.context.get('doc', {})
        new_version = self.db.replace_session(user_id=user_id,
                                              session_id=session_id,
                                              doc=doc)
        resp.status = falcon.HTTP_201
        req.context['result'] = {'session_id': session_id,
                                 'version': new_version}

class SessionsAction(object):
    """
    Handler for endpoint: /v1/sessions/{session_id}/action
    """

    def __init__(self, storage_driver):
        self.db = storage_driver

    def on_post(self, req, resp, session_id):
        # POST /v1/sessions/{session_id}/action
        # executes an action on the specified session
        user_id = req.get_header('X-User-ID') or ''
        doc = req.context.get('doc', {})
        # TODO: action could be:
        #   - start
        #   - end
        #new_tag = self.db.blablbaace_session(user_id=user_id,
        #                                     session_id=session_id,
        #                                     doc=doc)
        result, session_tag = 'success', 5
        resp.status = falcon.HTTP_200
        req.context['result'] = {'result': result, 'session_tag': session_tag}
