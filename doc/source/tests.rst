Freezer Tempest Tests
=====================

To run the tempest tests:

1. Install devstack with swift and the freezer [1]_ as well as the freezer-api [2]_ plugins by adding the following lines to you `local.conf`:

:: 

    enable_plugin freezer https://git.openstack.org/openstack/freezer master
    enable_plugin freezer-api https://git.openstack.org/openstack/freezer-api master
    enable_service s-proxy s-object s-container s-account

2. Inside your devstack VM, navigate to `/opt/stack/tempest`.

3. Run `ostestr -r freezer`


.. [1] https://github.com/openstack/freezer/blob/master/devstack/README.rst
.. [2] https://github.com/openstack/freezer-api/blob/master/devstack/README.rst

