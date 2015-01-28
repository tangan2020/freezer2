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
"""

from freezer.winutils import DisableFileSystemRedirection
from freezer.utils import create_subprocess
import os


def vss_create_shadow_copy(volume):
    """
    Create a new shadow copy for the windows file system
    :param volume: The letter of the windows volume e.g. c:\\
    :return: Shadow id
    """
    with DisableFileSystemRedirection():
        path = os.path.dirname(os.path.abspath(__file__))
        script = '{0}\\vss.ps1'.format(path)
        (out, err) = create_subprocess(['powershell.exe', script,
                                        '-volume', volume])
        if err != '':
            raise Exception('Error createing a new shadow copy on {0}'
                            .format(volume))
        for line in out.split('\n'):
            if 'ShadowID' in line:
                return line.split(':')[1].strip()


def vss_get_shadow(shadow_id):
    """
    Get the information about a shadow copy
    :param shadow_id: hexadecimal string of the shadow id
    :return: the location of the shadow volume
    """
    with DisableFileSystemRedirection():
        cmd = ['vssadmin', 'list', 'shadows',
               '/shadow={0}'.format(shadow_id)]
        (out, err) = create_subprocess(cmd)
        if err != '':
            raise Exception('Error getting shadow copy with id: {0}'
                            .format(shadow_id))
        for line in out.split('\n'):
            if 'Shadow Copy Volume' in line:
                return line.split(':')[1].strip()


def vss_delete_shadow(shadow_id):
    """
    Delete a shadow copy from the system after finish the backup
    :param shadow_id: hexadecimal string of the shadow id
    :return: the output of the subprocess
    """
    with DisableFileSystemRedirection():
        cmd = ['vssadmin', 'delete', 'shadows',
               '/shadow={0}'.format(shadow_id), '/quiet']
        (out, err) = create_subprocess(cmd)
        if err != '':
            raise Exception('Error deleting shadow copy with id {0}'
                            .format(shadow_id))
        return
