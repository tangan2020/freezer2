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

========================================================================
"""

from commons import FakeVss
from commons import FakeDisableFileSystemRedirection
from commons import FakeSubProcess6
from commons import FakeSubProcess5
from freezer import vss
from freezer.winutils import DisableFileSystemRedirection

import pytest
import os


class TestVss:

    def test_vss_create_shadow_copy(self, monkeypatch):
        # make a request to create a shadow copy
        fake_vss = FakeVss()
        monkeypatch.setattr(vss, 'vss_create_shadow_copy', fake_vss.vss_create_shadow_copy)
        assert type(vss.vss_create_shadow_copy('')) is str

        # test raise exception
        monkeypatch.setattr(vss, 'vss_create_shadow_copy', fake_vss.vss_create_shadow_copy_error)
        pytest.raises(Exception, vss.vss_create_shadow_copy)
        # test the script file exists in that directory
        # use a fake subprocess Popen
        # test the output
        monkeypatch.setattr(vss, 'vss_create_shadow_copy', fake_vss.vss_create_shadow_copy)
        assert 'ShadowID:' in vss.vss_create_shadow_copy('')

    def test_vss_get_shadow_copy(shadow_id, monkeypatch):
        # make a request to get a shadow copy
        fake_vss = FakeVss()
        monkeypatch.setattr(vss, 'vss_get_shadow_copy', fake_vss.vss_get_shadow_copy)
        assert type(vss.vss_get_shadow_copy('')) is str

        # test raise exception
        monkeypatch.setattr(vss, 'vss_get_shadow_copy', fake_vss.vss_get_shadow_copy_error)
        pytest.raises(Exception, vss.vss_get_shadow_copy)
        # use a fake subprocess Popen
        # test the output
        monkeypatch.setattr(vss, 'vss_get_shadow_copy', fake_vss.vss_get_shadow_copy)
        assert 'Shadow Copy Volume:' in vss.vss_get_shadow_copy('')

    def test_vss_delete_shadow_copy(shadow_id, monkeypatch):
        # make a request to delete a shadow copy
        fake_vss = FakeVss()
        monkeypatch.setattr(vss, 'vss_delete_shadow_copy', fake_vss.vss_delete_shadow_copy)
        assert vss.vss_delete_shadow_copy('') is True

        # test raise exception
        monkeypatch.setattr(vss, 'vss_delete_shadow_copy', fake_vss.vss_delete_shadow_copy_error)
        pytest.raises(Exception, vss.vss_delete_shadow_copy)
        # use a fake subprocess Popen
