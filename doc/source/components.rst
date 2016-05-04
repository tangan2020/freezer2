Freezer Components
==================

### Agent

[agent](https://github.com/openstack/freezer)

Multiprocessing Python software that runs at the client side where the data backup is executed. It can be executed as a standalone or by the Freezer Scheduler. The freezer-agent provides a flexible way to execute backup, restore, and perform other actions on a running system.

To provide flexibility in terms of data integrity, speed, performance, resources usage, and so on, the Freezer Agent offers a wide range of options to execute optimized backup according the available resources, such as:

  * Segments size (the amount of memory used)
  * Queues size (optimize backups where I/O, bandwidth, memory, or CPU is a constraint)
  * I/O Affinity and process priority (can be used with real time I/O and maximum user level process priority)
  * Bandwidth limitation
  * Client side Encryption (AES-256-CFB)
  * Compression (multiple algorithms supported as zlib, bzip2, xz/lzma)
  * Parallel upload to pluggable storage media (that is, upload backup to Swift and to a remote node by SSH, or upload to two or more independent Swift instances with different credentials, and so on)
  * Execute file-based incremental (such as tar), block-based incremental (such as rsync algorithm), and differential-based backup and restore
  * Multi platform: you can run it on hLinux, Windows, *BSD, and OSX
  * Automatic removal of old backups

### Scheduler

[Scheduler](https://github.com/openstack/freezer)

A client side component running on the node from where the data backup is executed. It consists of a daemon that retrieves the data from the freezer API and executes jobs (that is, backups, restore, admin actions, info actions, and pre- and/or post- job scripts) by running the Freezer Agent. The metrics and exit codes returned by the Freezer Agent are captured and sent to the Freezer API.

The scheduler manages the execution and synchronization of multiple jobs executed on a single node or multiple nodes. The status of the execution of all the nodes is saved through the API.

The Freezer scheduler takes care of uploading jobs to the API by reading job files on the file system. It also has its own configuration file where job sessions or other settings such as the Freezer API polling interval can be configured.
