#!/bin/bash
set +x

SERVICE_IP=127.0.0.1

if [ "X$1" != "X" ]; then
    SERVICE_IP=$1
fi

#SW="swift -v -V 2.0 -A http://$SERVICE_IP:5000/v2.0/ --os-username=admin --os-password=admin --os-tenant-name=admin"
SW="swift"

function get_status() {
  if [ $? -eq 0 ]; then
    echo "OK"
  else
    echo "FAIL"
  fi
}

sudo apt-get install python-swiftclient -y 2>&1 > /dev/null
source keystonerc

$SW post TEST 2>&1 > /dev/null
get_status

$SW list TEST 2>&1 > /dev/null
get_status

SOURCE_DIR='/etc/swift /etc/apache2'
$SW upload TEST $SOURCE_DIR 2>&1 > /dev/null
get_status

$SW delete TEST  2>&1 > /dev/null
get_status
