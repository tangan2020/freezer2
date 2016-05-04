Backups
=======

## Swift



## MySQL



## SSH



## Nova and Cinder Backups

If our data is stored on cinder volume or nova instance disk, we can implement file backup using nova snapshots or volume backups.

Nova backups:

If you provide nova arguments in the parameters, freezer assumes that all necessary data is located on instance disk and it can be successfully stored using nova snapshot mechanism.

For example if we want to store our MySQL located on instance disk, we will execute the same actions as in the case of lvm or tar snapshots, but we will invoke nova snapshot instead of lvm or tar.

After that we will place the snapshot in a Swift container as a dynamic large object.

container/<instance_id>/<timestamp> <- large object with metadata container_segments/<instance_id>/<timestamp>/segments...

Restore will create a snapshot from stored data and restore an instance from this snapshot. Instance will have different id and old instance should be terminated manually.

Cinder backups:

Cinder has its own mechanism for backups, and freezer supports it. But it also allows creating a glance image from volume and uploading to swift.

To use standard cinder backups please provide --cindernative-vol-id argument.



## Incremental Backups

The incremental backups is one of the most crucial features. The following basic logic happens when Freezer executes:

  * Freezer starts the execution and checks if the provided backup name for the current node already exists in Swift.
  * If the backup exists, then the Manifest file is retrieved. This is important as the Manifest file contains the information of the previous Freezer execution.



## Parallel Backups

Parallel backup can be executed only by config file. In config file you should create n additional sections that start with "storage:"

Example [storage:my_storage1], [storage:ssh], [storage:storage3]

Each storage section should have 'container' argument and all parameters related to the storage

Example: ssh-username, ssh-port

For swift storage you should provide additional parameter called 'osrc' Osrc should be a path to file with Openstack Credentials like:

    unset OS_DOMAIN_NAME
    export OS_AUTH_URL=http://url:5000/v3
    export OS_PROJECT_NAME=project_name
    export OS_USERNAME=username
    export OS_PASSWORD=secret_password
    export OS_PROJECT_DOMAIN_NAME=Default
    export OS_USER_DOMAIN_NAME=Default
    export OS_IDENTITY_API_VERSION=3
    export OS_AUTH_VERSION=3
    export OS_CACERT=/etc/ssl/certs/ca-certificates.crt
    export OS_ENDPOINT_TYPE=internalURL
    
Example of Config file for two local storages and one swift storage:

    [default]
    action = backup
    mode = fs
    path_to_backup = /foo/
    backup_name = mytest6
    always_level = 2
    max_segment_size = 67108864
    container = /tmp/backup/
    storage = local
    [storage:first]
    storage=local
    container = /tmp/backup1/
    [storage:second]
    storage=local
    container = /tmp/backup2/
    [storage:swift]
    storage=swift
    container = test
    osrc = openrc.osrc



## Advanced features

### Bandwidth limitation

Trickle for bandwidth limiting ( How it works ): We have 3 cases to handle 
  
1: User used --upload-limit or --download-limit from the cli We need to remove these limits from the cli arguments and then run trickle using subprocess
  
    freezer-agent --action backup -F /etc/ -C freezer --upload-limit = 1k


this will be translated to:

    trickle -u 1024 -d -1 freezer-agent --action backup -F /etc/ -C freezer
    

2: User used config files to execute an action

We need to create a new config file without the limits So we will get the all the arguments provided and remove limits then run trickle using subprocess


    [default]
    action = backup
    storage = ssh
    ssh_host = 127.0.0.1
    ssh_username = saad
    ssh_key = /home/saad/.ssh/saad
    container = /home/saad/backups_freezers
    backup_name = freezer_jobs
    path_to_backup = /etc
    upload_limit=2k
    download_limit=1k

and we are going to execute this job as follow

    freezer-agent --config /home/user/job1.ini


this will be translated to

     trickle -u 2048 -d 1024 freezer-agent --config /tmp/freezer_job_x21aj29


3: Hybrid using config file and cli options we will use a mix of both procedures: - remove limits (cli or config ) - reproduce the same command again with trickle

    freezer-agent --config /home/user/job2.ini --upload-limit 1k    