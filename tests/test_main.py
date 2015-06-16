"""Freezer main.py related tests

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

from commons import fake_create_job
from commons import FakeSys
from commons import BackupOpt1
from commons import FakeSwift
from commons import FakeSwiftClient, FakeSwiftClient1

from freezer.main import freezer_main
from freezer import job, swift
import swiftclient
from mock import patch, Mock
import pytest
import sys

from __builtin__ import True


def test_freezer_main(monkeypatch):
    fake_sys = FakeSys()
    monkeypatch.setattr(job, 'create_job', fake_create_job)
    monkeypatch.setattr(sys, 'exit', fake_sys.fake_sys_exit)
    with pytest.raises(SystemExit):
        freezer_main()
    
    monkeypatch.setattr(job, 'create_job', fake_create_job)
    monkeypatch.setattr(sys, 'argv', FakeSys.fake_sys_argv())
    assert freezer_main() is not None


def test_freezer_main_with_pre_exec_ok(monkeypatch):
    fake_sys = FakeSys()
    info_args1 = {
                'action' : 'info',
                'list_containers' : True,
                'pre_exec' : 'echo tutu',
                'force_action' : True 
    }
    popen=patch('freezer.pre_post_exec.subprocess.Popen')
    mock_popen=popen.start()
    mock_popen.return_value = Mock()
    mock_popen.return_value.communicate = Mock()
    mock_popen.return_value.communicate.return_value = ['some stderr']
    mock_popen.return_value.returncode = 0
    fakeswift = FakeSwift()
    fakeswiftclient = FakeSwiftClient()
    monkeypatch.setattr(swift, 'show_containers', fakeswift.fake_show_containers)
    monkeypatch.setattr(swiftclient, 'client', fakeswiftclient.client)
    monkeypatch.setattr(job, 'create_job', fake_create_job)
    assert freezer_main(info_args1) is not None
    popen.stop()


def test_freezer_main_with_pre_exec_ko(monkeypatch):
    fake_sys = FakeSys()
    info_args2 = {
                'action' : 'info',
                'list_containers' : True,
                'pre_exec' : 'echo titi',
                'force_action' : False 
    }
    popen=patch('freezer.pre_post_exec.subprocess.Popen')
    mock_popen=popen.start()
    mock_popen.return_value = Mock()
    mock_popen.return_value.communicate = Mock()
    mock_popen.return_value.communicate.return_value = ['some stderr']
    mock_popen.return_value.returncode = 1
    fakeswift = FakeSwift()
    fakeswiftclient = FakeSwiftClient()
    monkeypatch.setattr(job, 'create_job', fake_create_job)
    monkeypatch.setattr(swift, 'show_containers', fakeswift.fake_show_containers)
    monkeypatch.setattr(swiftclient, 'client', fakeswiftclient.client)
    with pytest.raises(SystemExit):
        freezer_main(info_args2)

    info_args2['force_action'] =  True
    assert freezer_main(info_args2) is not None
    popen.stop()


def test_freezer_main_with_post_exec(monkeypatch):
    fake_sys = FakeSys()
    info_args3 = {
                'action' : 'info',
                'list_containers' : True,
                'pre_exec' : None,
                'post_exec' : 'echo toto',
                'force_post' : False,
    }
    popen=patch('freezer.pre_post_exec.subprocess.Popen')
    mock_popen=popen.start()
    mock_popen.return_value = Mock()
    mock_popen.return_value.communicate = Mock()
    mock_popen.return_value.communicate.return_value = ['some stderr']
    mock_popen.return_value.returncode = 0
    fakeswift = FakeSwift()
    fakeswiftclient = FakeSwiftClient1()

    monkeypatch.setattr(swiftclient, 'client', fakeswiftclient.client)
    monkeypatch.setattr(swift, 'get_containers_list', fakeswift.fake_get_containers_list1)
    with pytest.raises(SystemExit):
        freezer_main(info_args3)
    
    assert not mock_popen.called
    info_args3['force_post'] =  True
    assert freezer_main(info_args3) is not None
    assert mock_popen.called
    
    info_args3['list_containers'] =  False
    monkeypatch.setattr(swift, 'show_containers', fakeswift.fake_show_containers)
    info_args3['force_post'] =  False
    assert freezer_main(info_args3) is not None
    assert (mock_popen.call_count == 1)
    info_args3['force_post'] =  True
    assert freezer_main(info_args3) is not None
    assert (mock_popen.call_count == 2)
    popen.stop()
    
