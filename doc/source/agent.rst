Freezer Agent
=============

How to use
~~~~~~~~~~

1. Credentials

Keystone v2.0 and v3 authentication is supported for freezer

v2.0::

    export OS_BACKUP_URL=http://192.168.33.10:9090
    export OS_AUTH_URL=http://192.168.33.10:5000/v2.0
    export OS_USERNAME=admin
    export OS_PASSWORD=quiet
    export OS_TENANT_NAME=admin
    export OS_REGION_NAME=RegionOne
    export OS_IDENTITY_API_VERSION=2
    

v3::

    export OS_BACKUP_URL=http://192.168.33.10:9090
    export OS_AUTH_URL=http://192.168.33.10:5000/v3
    export OS_USERNAME=admin
    export OS_PASSWORD=quiet
    export OS_PROJECT_DOMAIN_NAME=admin
    export OS_USER_DOMAIN_NAME=admin
    export OS_PROJECT_NAME=admin
    export OS_REGION_NAME=RegionOne
    export OS_IDENTITY_API_VERSION=3

    


Advanced features
~~~~~~~~~~~~~~~~~

1. Bandwidth limitation

Trickle for bandwidth limiting ( How it works ): We have 3 cases to handle 

1: User used --upload-limit or --download-limit from the cli We need to remove these limits from the cli arguments and then run trickle using subprocess::

    freezer-agent --action backup -F /etc/ -C freezer --upload-limit = 1k
    
this will be translated to::

    trickle -u 1024 -d -1 freezer-agent --action backup -F /etc/ -C freezer
    

2. User used config files to execute an action


We need to create a new config file without the limits so we will get the all the arguments provided and remove limits then run trickle using subprocess::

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


and we are going to execute this job as follow::

    freezer-agent --config /home/user/job1.ini


this will be translated to::

    trickle -u 2048 -d 1024 freezer-agent --config /tmp/freezer_job_x21aj29


Hybrid using config file and cli options we will use a mix of both procedures: - remove limits (cli or config ) - reproduce the same command again with trickle::

    freezer-agent --config /home/user/job2.ini --upload-limit 1k
    

2. How incremental works

The incremental backups is one of the most crucial features. The following basic logic happens when Freezer executes:

* Freezer starts the execution and checks if the provided backup name for the current node already exists in Swift.
* If the backup exists, then the Manifest file is retrieved. This is important as the Manifest file contains the information of the previous Freezer execution.
