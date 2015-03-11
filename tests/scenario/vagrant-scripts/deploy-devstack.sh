#!/bin/bash
set -x

PUBLIC_IP=$(hostname -I | awk '{print $2}')
USER=vagrant
CONFIG_FILE=devstack/local.conf
CREDS_FILE=keystonerc

rm $CONFIG_FILE $CREDS_FILE -f
rm devstack -rf
git clone https://git.openstack.org/openstack-dev/devstack
( cd devstack && git checkout stable/icehouse )

sudo cat > $CONFIG_FILE << _EOL_
[[local|localrc]]
HOST_IP=$PUBLIC_IP
DEST=/opt/stack
ADMIN_PASSWORD=admin
DATABASE_PASSWORD=\$ADMIN_PASSWORD
RABBIT_PASSWORD=\$ADMIN_PASSWORD
SERVICE_PASSWORD=\$ADMIN_PASSWORD
SERVICE_TOKEN=a682f596-76f3-11e3-b3b2-e716f9080d50

### LOGGING ###
LOGFILE=\$DEST/logs/stack.sh.log
LOGDAYS=1

### SERVICES ###
disable_all_services
enable_service key mysql s-proxy s-object s-container s-account

### SWIFT ###
SWIFT_HASH=66a3d6b56c1f479c8b4e70ab5c2000f5
SWIFT_REPLICAS=1
SWIFT_DATA_DIR=\$DEST/data/swift
GIT_BASE=http://github.com
_EOL_

sudo cat > $CREDS_FILE  << _EOL_
export OS_USERNAME=admin
export OS_PASSWORD=admin
export OS_AUTH_URL=http://$PUBLIC_IP:5000/v2.0
_EOL_

chown $USER.$USER -R *
cd devstack
su $USER -c './unstack.sh'
rm /opt/stack -rf
su $USER -c './stack.sh'
cd ..
source keystonerc
keystone service-list
sleep 5
keystone service-list
sleep 5
keystone service-list
