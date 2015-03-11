#!/bin/bash
set -x

HOST_IPS=$(hostname -I|sed 's/ /,/')
# Trim trailing spaces
HOST_IPS=$(echo $HOST_IPS)

# Proxy goes here
PROXY="$1"

sudo cat >> /etc/environment << _EOL_
export http_proxy=$PROXY
export https_proxy=$PROXY
export no_proxy=127.0.0.1,localhost,$HOST_IPS
_EOL_

sudo cat > /etc/apt/apt.conf.d/01proxies << _EOL_
Acquire::http::proxy "$PROXY";
Acquire::https::proxy "$PROXY";
_EOL_

sudo apt-get update
sudo apt-get upgrade -y
sudo apt-get install git-core -y

git config --global http.proxy $PROXY
git config --global https.proxy $PROXY

exit 0;
