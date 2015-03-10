#!/bin/bash
set -x

# Proxy goes here
PROXY="$1"

#sudo cat > keystonerc  << _EOL_
#_EOL_

cd ~vagrant
git clone https://github.com/isislovecruft/pyrsync.git
sudo chown vagrant.vagrant -R ~vagrant/
cd pyrsync
sudo python setup.py install


sudo pip -v --proxy $PROXY install docutils>=0.8.1
sudo pip -v --proxy $PROXY install pymongo
sudo pip -v --proxy $PROXY install pymysql

cd ~vagrant
git clone https://github.com/stackforge/freezer.git
sudo chown vagrant.vagrant -R ~vagrant/
cd freezer
sudo python setup.py install

cd ~vagrant
source keystonerc
cp keystonerc /vagrant/creds.sh

freezerc --file-to-backup /var/log --container TEST --backup-name backup1
