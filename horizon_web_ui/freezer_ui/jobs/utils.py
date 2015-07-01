# Licensed under the Apache License, Version 2.0 (the "License"); you may
#  not use this file except in compliance with the License. You may obtain
#  a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#  WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#  License for the specific language governing permissions and limitations
#  under the License.


def create_dict_action(**kwargs):
    """
    Create a dict only with values that exists so we avoid send keys with
    None values
    """
    return {k: v for k, v in kwargs.items() if v}


d = {
    "job_actions": [
        {
            "action_id": "da59da04121542fe8a263ee0bd37cbe8",
            "freezer_action": {
                "action": "backup",
                "backup_name": "freezer-fs-etc-apache",
                "client_os": "Linux",
                "compression": "gzip",
                "container": "freezer_backup_devstack_1",
                "download_limit": -1,
                "max_level": 6,
                "max_priority": True,
                "max_segment_size": 67108864,
                "mode": "fs",
                "optimize": "speed",
                "os_auth_ver": "2",
                "path_to_backup": "/etc/apache",
                "upload_limit": -1
            },
            "max_retries": 3,
            "max_retries_interval": 20
        }
    ]
}

initial = {}
tmp = {}
action_id = 'da59da04121542fe8a263ee0bd37cbe8'

for action in d['job_actions']:
    if action['action_id'] == action_id:
        tmp = create_dict_action(**action)

print tmp
