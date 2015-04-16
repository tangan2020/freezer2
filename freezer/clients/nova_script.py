from cinder import cinder
from nova import nova
from glance import glance
from glance import glance_shell
import time


image_id = "6285723e-845d-4c44-8a2e-40663a3563cf"
instance_name = "cinder-demo-instance"
image_name = "cinder-demo-image"
image_volume_name = "cinder-demo-image-volume"
volume_name = "cinder-demo-volume"
snapshot_name = "cinder-demo-snapshot"
mountpoint = "/dev/vdc"
sleep_time = 5
mykey = "MyTestPair"
floatingip = "15.126.204.237"



# print nova.servers.list()
# print nova.flavors.list()


for snapshot in cinder.volume_snapshots.findall(display_name=snapshot_name):
    print "[*] Deleting existed snapshot: " + snapshot_name
    print snapshot.__dict__
    print snapshot.id
    cinder.volume_snapshots.delete(snapshot)
    while snapshot.status not in ["available", "error"]:
        try:
            print "[*] Snapshot status: " + snapshot.status
            time.sleep(sleep_time)
            snapshot = cinder.volume_snapshots.get(snapshot.id)
        except Exception as e:
            print "[*] Exception getting snapshot status"



for volume in cinder.volumes.findall(display_name=volume_name):
    print "[*] Deleting existed volumes: " + volume_name
    print volume.__dict__
    print volume.id
    if volume.status == "in-use":
        for attachment in volume.attachments:
            nova.volumes.delete_server_volume(attachment['server_id'],
                                              volume.id)
    while volume.status not in ["available", "error"]:
        try:
            print "[*] Volume status: " + volume.status
            time.sleep(sleep_time)
            volume = cinder.volumes.get(volume.id)
        except Exception as e:
            print "[*] Exception getting volume status"


    cinder.volumes.delete(volume)

for server in nova.servers.findall(name=instance_name):
    print "[*] Deleting existed server: " + instance_name
    nova.servers.delete(server)
    print server.status
# for image in nova.images.findall(name=image_name):
#     print "[*] Deleting existed image: " + image_name
#     glance.images.delete(image.id)


flavor = nova.flavors.get(100)
image = nova.images.get("75d47d10-fef8-473b-9dd1-fe2f7649cb41")
server = nova.servers.create(instance_name, image, flavor, key_name=mykey)
while server.status != "ACTIVE":
    try:
        print "[*] Server status: " + server.status
        server = nova.servers.get(server)
        time.sleep(sleep_time)
    except Exception as e:
        print "[*] Exception getting server status"
nova.servers.add_floating_ip(server, floatingip)
# snapshot = server.create_image(image_name)
volume = cinder.volumes.create(size=10, display_name=volume_name)

while volume.status != "available":
    try:
        print "[*] Volume status: " + volume.status
        volume = cinder.volumes.get(volume.id)
        time.sleep(sleep_time)
    except Exception as e:
        print e
        print "[*] Exception getting volume status"

snapshot = cinder.volume_snapshots.create(volume_id=volume.id,
                                          display_name=snapshot_name)

while snapshot.status != "available":
    try:
        print "[*] Snapshot status: " + snapshot.status
        snapshot = cinder.volume_snapshots.get(snapshot.id)
        time.sleep(sleep_time)
    except Exception as e:
        print e


copy_volume = cinder.volumes.create(size=10, snapshot_id=snapshot.id)

while copy_volume.status != "available":
    try:
        print "[*] Volume status: " + copy_volume.status
        copy_volume = cinder.volumes.get(copy_volume.id)
        time.sleep(sleep_time)
    except Exception as e:
        print e
        print "[*] Exception getting volume status"

print cinder.volumes.upload_to_image(copy_volume, False, image_volume_name, "bare", "raw")



glance_shell.do_image_download(copy_volume.id)

#
# file_name = "%s.img" % img.name
# image_file = open(file_name, 'w+')
#
# for chunk in img.data():
#     image_file.write(chunk)


print "volume.status"
print volume.status
print server.status
print volume.__dict__
nova.volumes.create_server_volume(server_id=server.id,
                                  volume_id=volume.id,
                                  device=mountpoint)
#volume.attach(instance_uuid=server.id, mountpoint=mountpoint)
#print glance.images.get(image.id).__dict__
#nova.servers.delete(server)
print list(map(lambda x: x.__dict__, nova.servers.list()))
