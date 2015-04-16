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

Freezer LVM related functions
"""

#from freezer.utils import (
#    create_dir, get_vol_fs_type, validate_all_args, get_mount_from_path)

import re
import os
import subprocess
import logging
import time


import cinderclient
from cinderclient.v2 import client as ciclient

### Func ###

def clean_up(obj, skip_id=None):
    for elem in obj.list():
        if elem.id == skip_id:
            continue
        try:
            while elem.status == 'available':
                print 'Delete: ', elem.id
                obj.delete(elem.id)
                elem = obj.get(elem.id)
                time.sleep(1)
        except cinderclient.exceptions.BadRequest:
            pass
        except cinderclient.exceptions.NotFound:
            pass


### MAIN ###
#os.environ['no_proxy'] += ',10.199.199.200'
#print os.environ['no_proxy']
for i in os.environ:
    if i.startswith("OS_") and "PASSWORD" not in i:
        print i, os.environ[i]

CINDER_CONN = ciclient.Client(
        auth_url=os.environ["OS_AUTH_URL"],
        username=os.environ["OS_USERNAME"],
        api_key=os.environ["OS_PASSWORD"],
        project_id=os.environ["OS_TENANT_NAME"],
        region_name=os.environ["OS_REGION_NAME"],
        service_type='volume'
        )

volume_new = False

try:
    volume_new = CINDER_CONN.volumes.create(
            1,
            name='additional_space',
            description='A disk to attach to VMs'
            )
except cinderclient.exceptions.OverLimit:
    pass

time.sleep(2)

assert volume_new and volume_new in CINDER_CONN.volumes.list()
print CINDER_CONN.volumes.list()

# Delete volumes without just creates
#clean_up(CINDER_CONN.volumes, volume_new.id)
clean_up(CINDER_CONN.backups)

timestamp = int(time.time())
backup = CINDER_CONN.backups.create(
        volume_id=volume_new.id,
        container='cinder_container',
        name='cinder_backup_%s' % timestamp,
        description=str(timestamp)
        )

print "BACKUP INFO:"
print backup.status
print backup.id
print backup.container
print backup.name


while backup.status != "available":
    time.sleep(2)
    backup = CINDER_CONN.backups.get(backup.id)
    print backup.status

# Delete volumes
print CINDER_CONN.volumes.list()
#clean_up(CINDER_CONN.volumes)

restore = CINDER_CONN.restores.restore(
        backup_id=backup.id
        )

print "RESTORE INFO:"
print restore.__dict__
print restore.volume_id