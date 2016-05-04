Restore you backups
===================

Restore of a MySQL backup
~~~~~~~~~~~~~~~~~~~~~~~~~

Execute a MySQL restore of the backup name holly-mysql. Let's stop mysql service first::

    sudo service mysql stop


1. Using the agent::

    sudo freezer-agent --action restore --container freezer_foobar-container-2 --backup-name mysq-prod --hostname db-HP-DL380-host-001 --restore-abs-path /var/lib/mysql --restore-from-date "2014-05-23T23:23:23"

2. Using python-freezerclient

Create a restore file in **/tmp/job_restore.conf**::

     {
    	"job_actions": [
        	{
            	"freezer_action": {
                	"action": "restore",
                	"restore_abs_path": "/var/lib/mysql",
                	"restore_from_host": "test_machine_1",
                	"backup_name": "freezer-db-mysql",
                	"container": "freezer_backup_devstack_1"
            	},
        	"max_retries": 5,
        	"max_retries_interval": 60,
        	"mandatory": true
        	}
    	],
    	"description": "mysql test restore"
	 }

Save the job

1. kilo, liberty and mitaka::

    freezer-scheduler job-create -c client_node_1 --file /tmp/job_restore.conf
	
2. newton and onwards::

    freezer job-create -C client_node_1 --file /tmp/job_restore.conf


Start the job

1. kilo, liberty and mitaka::

    freezer-scheduler job-start -j job_id
	
2. newton and onwards::

    freezer job-start job_id


And finally restart mysql::

    sudo service mysql start



Restore of a MongoDB backup
~~~~~~~~~~~~~~~~~~~~~~~~~~~
::

    sudo freezer-agent --action restore --container freezer_foobar-container-2 --backup-name mongobigdata --hostname db-HP-DL380-host-001 --restore-abs-path /var/lib/mongo --restore-from-date "2014-05-23T23:23:23"


Restore a filesystem backup
~~~~~~~~~~~~~~~~~~~~~~~~~~~

Example using SSH

1. Using the agent::

     freezer-agent --action restore --mode fs --backup-name ssh_backup --container f/home/remote_machine/storage --restore_abs_path /home/vagrant/important_dir --restore_from_host test_machine_1  --storage ssh --ssh-username ubuntu --ssh-key ~/.ssh/id_rsa --ssh-host 8.8.8.8
