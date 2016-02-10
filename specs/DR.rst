======================
Disaster Recovery
======================

This blueprint introduces the DR capability to Freezer.

The concept of DR is quite large and various approaches are possible.
In Freezer has always been approached the “restore” your systems in case
of disaster. Even if this approach is fine in some cases, it’s the cheapest
approach, but sometimes this is not an acceptable (RTO/RPO requirements) and
a less invasive solution is needed (usually more expensive to build and
maintain) to achieve smaller RTO/RPO’s.

Goals
------

1)	Leverage OpenStack capability to monitor the status of the compute
nodes and provide the functionality of automatic/manual node evacuation in
case of failure of a compute node.

2)	Evacuate an entire data center or, in case is needed, even live migrate
the instances from a DC to another DC.

3)	Support minimum 2 DC in both active/active and active/passive DC
configuration.

4)	The floating IP’s internet routing need to be redirected to the DR DC
in case of disaster/migration of workload.

Requirements
-------------

1)  Assume we have an OpenStack Cloud deployed on 2 different DC, and the
    controllers split between the two sites, share (need to be replicated) the
    same DB, Block Storage and Object Storage.

    - OS DB should be replicated over the DC that are part of the DR solution,
      this is needed so that all the OS services can be consistent on all DC's
      (ex. cinder will see the same volumes on all sites).
      This can be done in master-master or master-slave, to meet eventually
      specific requirements.
    - Block storage used as Cinder backend need to be configured implemented in
      a distributed way over the sites that are part of the DR
    - Object storage need to be distributed, same as block storage
    - Glance backend follow the same pattern as block/object storage
    - In case of ephemeral storage on compute nodes, as per evacuation
      requirements, need to be on a shared storage (ex. mounted via nfs) that
      need to be replicated over the DC’s.

3)  Each node resolve the controllers/db/storage nodes names with IP located in
    the same DC (ex. Using  a loadbalancer or GeoDNS or ad hoc /etc/hosts).

4)  In case of 2 DC implementation the split brain problem arises in case of
    disaster in one DC on storage cluster and DB's. For this reason, usually, some
    action need to be taken on the storage cluster and DB to gain quorum after the
    disaster occurs.



Implementation
------------------
In freezer-agent we need to implement a reporting mechanism that during the
usual polling on the API, the status of the hypervisor (if this functionality
is enabled) should be added to the normal response.
In the freezer-api there should be a separate process/thread that implement the
functionality explained in Goal 1 and 2.

Goal 1
-----------
The following diagram shows the algorithm that can be used to achieve goal 1.

.. image:: failover.png

The architecture should be pluggable, at least for the:

-	Evacuation
-	Fencing
-	Monitoring
-	Notifications

All this components of the workflow should be loadable as plugins and be able
to use multiple plugins at the same time (ex. have multiple monitoring systems
checked before the evacuations). This is very important for the platform to be
customizable simply writing a new plugin to implement specific behaviors or
integrating different technologies. Both automatic evacuation and manual
evacuation should be supported.

Goal 2
-----------------
Once the part regarding the goal 1 is implemented, the same mechanism of
evacuation but in larger scale can be leveraged to evacuate an entire DC.
This workflow need to be implemented in an elastic and adaptable way.

The following architecture could be a reference example:

.. image:: dr.png

In case of a disaster on one of the two DC at least the following actions need
to be taken:

-   Before activating the DR workflow, some actions possibly need to be taken
    to avoid the failed DC to go back online and create a conflict with the DR
    site.  Since the nature of the disaster can be of various form, this
    activity is extremely difficult to automate and too few assumptions can be
    taken (ex. the failed site is not any more remotely accessible)
-   Turn on all the compute nodes in the DR site, via ipmi, cobbler, ironic
    and/or other mechanisms. This can be extended in future implementations to
    use ironic, cobbler (or alternative) to deploy compute nodes that can be
    shared between different OpenStack instances! (if RTO/RPO meet the
    additional time needed to do so)
-   Interact with the database to gather the quorum on the DR site (ex.: elect
    to master the slaves)
-   Interact with the block storage (ceph in the previous example) to gather
    the quorum (ex. remove the nodes from the failed DC) and possibly decrease
    the number of replica (ex.: from 3 to 2) to alleviate the replication that
    get triggered by this action
-   Interact with the object storage (swift, ceph or alternatives) to gather
    the quorum on the DR site (if ceph is used for bot block-object  this is
    probably not needed).
-   Orchestrate the evacuation of the nodes from the failed DC to the DR site.
-   Using anycast or similar, change the shortest path of the ip/networks
    affected by the failure to the DR site.

Similar as the approach for Goal 1, the implementation of previous actions, the
following components need to be pluggable (to be easily extensible,
customizable and configurable):

-   Power management (turn on nodes on DR site, using ipmi or alternative
    methods).
-   Database management
-   Block storage management
-   Object storage management
-   Evacuation (sharing code with goal 1 implementation)
-   Routing management (anycast, BGP, OSPF ....)

==========================
Architecture
==========================



.. image:: DR_Freezer_arch_03.png


Reference
---------------

http://galeracluster.com/2015/07/geo-distributed-database-clusters-with-galera/

http://docs.openstack.org/arch-design/multi-site-user-requirements.html

http://docs.openstack.org/arch-design/multi-site-user-requirements.html#workload-characteristics

http://docs.openstack.org/openstack-ops/content/scaling.html

https://openstack.nimeyo.com/58101/openstack-operators-milti-site-keystone-%26-galera


