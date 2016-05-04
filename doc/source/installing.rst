Installing Freezer
==================

*Note* If you want to install an specific branch, make sure to do the follwing steps for each repo::

	git clone -b stable/mitaka https://github.com/openstack/freezer



Global Requirenments
~~~~~~~~~~~~~~~~~~~~

  * python
  * git
  * OpenSSL
  * Sync
  * GNU Tar >= 1.26

Debian / Ubuntu
~~~~~~~~~~~~~~~

1. Dependencies


  * libffi-dev
  * libssl-dev
  * python-dev


2. From source
::

    git clone http://github.com/openstack/freezer


if you want to install a stable branch it is recommended to clone the branch directly::

    git clone -b stable/kilo http://github.com/openstack/freezer
    cd freezer
    virtualenv .venv
    source .venv/bin/activate
    pip install -e .


3. From pip
::

    pip install freezer


Windows
~~~~~~~

1. Dependencies

*only python 2.7 is supported at this time*

  * Microsoft Visual C++ Compiler for Python 2.7 http://aka.ms/vcpython27
  * PyWin32 for python 2.7 http://sourceforge.net/projects/pywin32/files/pywin32/Build%20219/
  * Sync https://technet.microsoft.com/en-us/sysinternals/bb897438.aspx)
  * GNU Tar binaries we recommend to follow this guide https://github.com/openstack-freezer-utils/freezer-windows-binaries#windows-binaries-for-freezer) to install them
  * OpenSSL pre-compiled for windows https://wiki.openssl.org/index.php/Binaries or direct download https://indy.fulgan.com/SSL/openssl-1.0.1-i386-win32.zip
  
2. Add binaries to Windows Path

Go to **Control Panel** **System and Security** **System** and then **Advanced System Settings**, and click **Environment Variables** under **System Variables** edit **Path** and append in the end.::

    C:\\Sync;C:\\OpenSSL-Win64\\bin;C:\\Python27;C:\\Python27\\Lib\\site-packages\\;C:\\Python27\\Scripts\\


3. Install Windows Scheduler

Freezer scheduler on windows run as a windows service and it needs to be installed as a user service.

open cmd.exe or powershell as Administrator::

    whoami
    cd C:\\Python27\\Lib\\site-packages\\freezer\\scheduler
    python win_service.py --username {whoami} --password {pc-password} install



4. Unofficial Installer for Windows

Freezer offers a windows installer https://github.com/openstack-freezer-utils/freezer-windows-installer#windows-freezer-installer supported by the community.