#!/bin/bash
set -x

#MY_IP=$(ifconfig eth0 | awk '/inet addr/{print substr($2,6)}')

#sudo cat >> /etc/environment << _EOL_
#export http_proxy=http://proxy.sdc.hp.com:8080/
#export https_proxy=https://proxy.sdc.hp.com:8080/
#export no_proxy=127.0.0.1,localhost,$MY_IP
#_EOL_

#sudo cat > /etc/apt/apt.conf.d/01proxies << _EOL_
#Acquire::http::proxy "http://proxy.sdc.hp.com:8080/";
#Acquire::https::proxy "https://proxy.sdc.hp.com:8080/";
#_EOL_

#sudo apt-get update
#sudo apt-get -y upgrade
#sudo apt-get install -y git-core

#git config --global http.proxy  http://proxy.sdc.hp.com:8080
#git config --global https.proxy  https://proxy.sdc.hp.com:8080
git clone https://git.openstack.org/openstack-dev/devstack

sudo cat > devstack/local.conf << _EOL_
[[local|localrc]]
#HPST_IP=10.20.30.40
DEST=/opt/stack
ADMIN_PASSWORD=admin
DATABASE_PASSWORD=\$ADMIN_PASSWORD
RABBIT_PASSWORD=\$ADMIN_PASSWORD
SERVICE_PASSWORD=\$ADMIN_PASSWORD
SERVICE_TOKEN=a682f596-76f3-11e3-b3b2-e716f9080d50
##logging
LOGFILE=\$DEST/logs/stack.sh.log
LOGDAYS=1
###services
disable_all_services
enable_service key mysql s-proxy s-object s-container s-account
##swift
SWIFT_HASH=66a3d6b56c1f479c8b4e70ab5c2000f5
SWIFT_REPLICAS=1
SWIFT_DATA_DIR=\$DEST/data/swift
GIT_BASE=http://github.com
_EOL_

sudo cat > keystonerc  << _EOL_
unset OS_USERNAME
unset OS_PASSWORD
unset OS_TENANT_NAME
unset OS_AUTH_URL
unset OS_REGION_NAME
unset OS_TENANT_ID

export OS_USERNAME=admin
export OS_PASSWORD=admin
export OS_TENANT_NAME=admin
export OS_AUTH_URL=http://127.0.0.1:35357/v2.0
export OS_REGION_NAME=RegionOne
_EOL_

chown vagrant:vagrant -R *
cd devstack
su vagrant -c './unstack.sh'
su vagrant -c './stack.sh'
cd ..
source keystonerc
keystone service-list
sleep 5
keystone service-list
sleep 5
keystone service-list
echo 'export OS_TENANT_ID='$(keystone tenant-list | awk '/\ admin\ / {print $2}') >> keystonerc
