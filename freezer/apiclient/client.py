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

client interface to the Freezer API
"""

import argparse
import socket

from openstackclient.identity import client as identity_client
from openstackclient.api import auth
from keystoneclient import session as keystone_session
from os_client_config import config as cloud_config

from backups import BackupsManager
from registration import RegistrationManager
from jobs import JobManager
from actions import ActionManager
from sessions import SessionManager


FREEZER_SERVICE_TYPE = 'backup'


class cached_property(object):

    def __init__(self, func):
        self.__doc__ = getattr(func, '__doc__')
        self.func = func

    def __get__(self, obj, cls):
        if obj is None:
            return self
        value = obj.__dict__[self.func.__name__] = self.func(obj)
        return value


class Client(object):
    def __init__(self,
                 version='1',
                 token=None,
                 username=None,
                 password=None,
                 tenant_name=None,
                 auth_url=None,
                 session=None,
                 endpoint=None,
                 opts=None):
        self.opts = opts or identity_client.build_option_parser(
            argparse.ArgumentParser()
        ).parse_args()
        if token:
            self.opts.os_token = token
        if username:
            self.opts.os_username = username
        if password:
            self.opts.os_password = password
        if tenant_name:
            self.opts.os_tenant_name = tenant_name
            self.opts.os_project_name = tenant_name
        if auth_url:
            self.opts.os_auth_url = auth_url
        if endpoint:
            self.opts.os_url = endpoint
        self._session = session
        self.version = version

        self.backups = BackupsManager(self)
        self.registration = RegistrationManager(self)
        self.jobs = JobManager(self)
        self.actions = ActionManager(self)
        self.sessions = SessionManager(self)

    @staticmethod
    def _get_session(opts, **kwargs):
        auth_plugin_name = auth.select_auth_plugin(opts)
        (auth_plugin, auth_params) = auth.build_auth_params(auth_plugin_name,
                                                            opts)
        auth_p = auth_plugin.load_from_options(**auth_params)
        session = keystone_session.Session(auth=auth_p, **kwargs)

        return session

    @cached_property
    def session(self):
        if self._session:
            return self._session
        cloud = cloud_config.OpenStackConfig().get_one_cloud(
            argparse=self.opts
        )
        _session = self._get_session(cloud, verify=False)
        return _session

    @cached_property
    def endpoint(self):
        if self.opts.url:
            endpoint = self.opts.url
        else:
            auth_ref = self.session.auth.get_auth_ref(self.session)
            endpoint = auth_ref.service_catalog.url_for(
                service_type=FREEZER_SERVICE_TYPE,
                endpoint_type='public',
            )
        return endpoint

    @property
    def auth_token(self):
        return self.session.get_token()

    @cached_property
    def client_id(self):
        return '{0}_{1}'.format(self.session.auth._project_id,
                                socket.gethostname())
