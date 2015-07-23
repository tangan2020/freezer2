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

import unittest
from mock import Mock, patch
import argparse

from freezer.apiclient import client
from freezer.apiclient import exceptions


class TestClientMock(unittest.TestCase):

    def create_mock_endpoint(self, service_id):
        m = Mock()
        m.service_id = service_id
        m.publicurl = 'http://frezerapiurl:9090'
        return m

    def create_mock_service(self, name, id):
        m = Mock()
        m.name = name
        m.id = id
        return m

    def setUp(self):
        self.opts = argparse.Namespace()
        self.opts.url = 'yankee'

    @patch('freezer.apiclient.client.argparse')
    def test_client_new(self, mock_argparse):
        # mock_parser = Mock()
        # mock_parser.parse_args.return_value = self.opts
        # mock_argparse.ArgumentParser.return_value = mock_parser
        c = client.Client(opts=self.opts)
        self.assertIsInstance(c, client.Client)

    @patch('freezer.apiclient.client.argparse')
    def test_client_new_with_kwargs(self, mock_argparse):
        kwargs = {'token': 'alpha',
                  'username': 'bravo',
                  'password': 'charlie',
                  'tenant_name': 'delta',
                  'auth_url': 'echo',
                  'session': 'foxtrot',
                  'endpoint': 'golf',
                  'version': 'hotel'}
        c = client.Client(**kwargs)
        self.assertIsInstance(c, client.Client)
        self.assertEqual(c.opts.os_token, 'alpha')
        self.assertEqual(c.opts.os_username, 'bravo')
        self.assertEqual(c.opts.os_password, 'charlie')
        self.assertEqual(c.opts.os_tenant_name, 'delta')
        self.assertEqual(c.opts.os_project_name, 'delta')
        self.assertEqual(c.opts.os_auth_url, 'echo')
        self.assertEqual(c._session, 'foxtrot')
        self.assertEqual(c.opts.os_url, 'golf')
        self.assertEqual(c.version, 'hotel')

    @patch('freezer.apiclient.client.keystone_session')
    @patch('freezer.apiclient.client.auth')
    @patch('freezer.apiclient.client.argparse')
    def test_client_create_session(self, mock_argparse, mock_os_auth, mock_os_ksession):
        c = client.Client(opts=self.opts)
        mock_auth_plugin = Mock()
        mock_auth_plugin.load_from_options.return_value = Mock()
        mock_os_auth.build_auth_params.return_value = (mock_auth_plugin, {})
        mock_os_ksession.Session.return_value = 45
        self.assertIsInstance(c, client.Client)
        session = c._get_session(self.opts)
        self.assertEquals(session, 45)

    @patch('freezer.apiclient.client.argparse')
    def test_get_session_user_provided(self, mock_argparse):
        c = client.Client(opts=self.opts, session=Mock())
        self.assertIsInstance(c.session, Mock)

    @patch.object(client.Client, '_get_session')
    @patch('freezer.apiclient.client.argparse')
    def test_get_session(self, mock_argparse, mock__get_session):
        mock__get_session.return_value = Mock()
        c = client.Client(opts=self.opts)
        self.assertIsNone(c._session)
        self.assertIsInstance(c.session, Mock)

    @patch('freezer.apiclient.client.argparse')
    def test_get_auth_token(self, mock_argparse):
        mock_parser = Mock()
        mock_parser.parse_args.return_value = self.opts
        mock_argparse.ArgumentParser.return_value = mock_parser
        mock_session = Mock()
        mock_session.get_token.return_value = 33
        self.opts.url = 'yankee'
        c = client.Client(opts=self.opts, session=mock_session)
        self.assertEqual(c.auth_token, 33)

    @patch('freezer.apiclient.client.argparse')
    def test_get_endpoint_providing_opts_url(self, mock_argparse):
        self.opts.url = 'zulu'
        c = client.Client(opts=self.opts)
        self.assertEqual(c.endpoint, 'zulu')

    @patch.object(client.Client, 'session')
    @patch('freezer.apiclient.client.argparse')
    def test_get_endpoint_using_session(self, mock_argparse, mock_session):
        auth_ref = Mock()
        auth_ref.service_catalog.url_for.return_value = 'sierra'
        mock_session.auth.get_auth_ref.return_value = auth_ref
        opts = argparse.Namespace()
        opts.url = ''
        c = client.Client(opts=opts)
        self.assertEqual(c.endpoint, 'sierra')

    @patch.object(client.Client, 'session')
    @patch('freezer.apiclient.client.socket')
    def test_get_default_client_id(self, mock_socket, mock_session):
        mock_socket.gethostname.return_value = 'popeye'
        mock_session.auth._project_id = 'toons'
        c = client.Client(opts=self.opts)
        self.assertEquals(c.client_id, 'toons_popeye')

