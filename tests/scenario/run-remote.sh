#!/bin/bash

REMOTE_USER=vagrant
REMOTE_PASS=vagrant
REMOTE_HOST=10.30.40.50

if [ ! -e /usr/bin/sshpass ]; then
    sudo apt-get install sshpass -y || sudo yum install sshpass -y
fi
if [ ! -e /usr/bin/rsync ]; then
    sudo apt-get install rsync -y || sudo yum install rsync -y
fi

ssh-keygen -R ${REMOTE_HOST}
sshpass -p ${REMOTE_PASS} ssh -o StrictHostKeyChecking=no ${REMOTE_USER}@${REMOTE_HOST} echo
sshpass -p ${REMOTE_PASS} rsync -azvr --exclude '.git/' --exclude '.vagrant' --exclude '.tox' \
    --exclude '*.pyc' ./../../ ${REMOTE_USER}@${REMOTE_HOST}:~/freezer
# Quotes below are important and without them tests will run on the localhost
sshpass -p ${REMOTE_PASS} ssh ${REMOTE_USER}@${REMOTE_HOST} 'cd freezer/tests/scenario/ && sudo ./run-local.py'

exit 0;
