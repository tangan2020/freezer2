=================
freezer-scheduler
=================

SYNOPSIS
========

freezer-scheduler [<args>] action

DESCRIPTION
===========

freezer-scheduler is being used to schedule backup and restore of different
cloud resources.
It can also be used to schedule admin operations on your backup like (remove
old backups, list backups, ...).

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
