=======
Freezer
=======

Freezer is a Backup as a Service platform that helps you to automate
the data backup and restore process.

The following features are available:

-  Backup your filesystem using snapshot to swift
-  Strong encryption supported: AES-256-CFB
-  Backup your file system tree directly (without volume snapshot)
-  Backup your journaled MongoDB directory tree using lvm snap to swift
-  Backup MySQL DB with lvm snapshot
-  Restore your data automatically from Swift to your file system
-  Low storage consumption as the backup are uploaded as a stream
-  Flexible Incremental backup policy
-  Data is archived in GNU Tar format
-  Data compression with gzip
-  Remove old backup automatically according the provided parameters
-  Web Interface integrated in Horizon
-  API integrated with Keystone for the authentication

The Backup as a Service platform is composed by 3 indipendent components:
=========================================================================

1) Freezer client (freezerc):
=============================
It's the client running on the node where you want to backup the data from
and/or restore the data to.
The source code and further info are available under the directory
freezer/freezerc of the main repository.

2) Web interface:
=================
The Web UI is integrated in Horizon and help the user to configure backups,
show metrics, diplay backups settings and more.
The source code and further info are available under the directory
freezer/horizon_web_ui of the main repository.

3) API:
=======
The API service is mainly used to store and retrieve backup configuration,
change settings and many other features.
he source code and further info are available under the directory
freezer/freezer_api of the main repository.

