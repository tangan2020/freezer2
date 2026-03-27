=================
freezer-scheduler
=================

---------------------------------
backup and restore your resources
---------------------------------

:Author: openstack@lists.openstack.org
:Date:   2017-09-19
:Copyright: OpenStack Foundation
:Version: 1.0.0
:Manual section: 1
:Manual group: cloud backup and restore

DESCRIPTION
===========

freezer-scheduler is being used to schedule backup and restore of different cloud resources, It can also be used to schedule admin operations on your backup like (remove old backups, list backups, ...). More information about OpenStack Freezer is at https://docs.openstack.org/freezer/latest/.

OPTIONS
========
.. autoprogram:: cli_parsers:get_scheduler_parser()
   :prog: freezer-scheduler


SEE ALSO
========

* `OpenStack Freezer <https://docs.openstack.org/freezer/latest/>`__

BUGS
====

* Freezer bugs are managed at Launchpad `Bugs : Freezer <https://bugs.launchpad.net/freezer>`__
