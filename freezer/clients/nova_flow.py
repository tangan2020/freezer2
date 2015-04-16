from cinder import cinder
from nova import nova
from glance import glance
from glance import glance_shell
from taskflow import retry
import time

# image_id = "6285723e-845d-4c44-8a2e-40663a3563cf"
# instance_name = "cinder-demo-instance"
# image_name = "cinder-demo-image"
# image_volume_name = "cinder-demo-image-volume"
# volume_name = "cinder-demo-volume"
# snapshot_name = "cinder-demo-snapshot"
# mountpoint = "/dev/vdc"
# sleep_time = 5
# mykey = "MyTestPair"
# floatingip = "15.126.204.237"


from taskflow.types import notifier

ANY = notifier.Notifier.ANY


def flow_watch(state, details):
    print('Flow => %s' % state)


def task_watch(state, details):
    print('[*] %s => %s' % (details.get('task_name'), state))


def provide_snapshot_name():
    return 'cinder-demo-snapshot'


def provide_image_id():
    return '6285723e-845d-4c44-8a2e-40663a3563cf'


def provide_download_image_name():
    return "a6fb9539-ebb7-4e52-b7e8-26dd53c91711"


def provide_image_volume_name():
    return "cinder-demo-image-volume"


def provide_instance_name():
    return "cinder-demo-instance"


def provide_image_name():
    return "cinder-demo-image"


def provide_instance(instance_name, key_name):
    flavor = nova.flavors.get(100)
    image = nova.images.get("75d47d10-fef8-473b-9dd1-fe2f7649cb41")
    server = nova.servers.create(name=instance_name,
                                 image=image,
                                 flavor=flavor,
                                 key_name=key_name)
    while server.status != "ACTIVE":
        try:
            print "[*] Server status: " + server.status
            server = nova.servers.get(server)
            time.sleep(5)
        except Exception as e:
            print "[*] Exception getting server status"
    return server


def provide_volume_name():
    return "cinder-demo-volume"


def provide_mountpoint():
    return "/dev/vdc"


def provide_key_name():
    return "MyTestPair"


def provide_floating_ip():
    return "15.126.204.237"


def download_image(download_image_name):
    data = glance.images.data(download_image_name)
    print len(data)
    i = 0
    import zlib
    compress_obj = zlib.compressobj(9)
    for chunk in data:
        i += 1
        print "Chunk: %s" % i
        yield compress_obj.compress(chunk)
        #print len(chunk)

    reminder = compress_obj.flush()
    if reminder:
        yield reminder

    #file_name = "%s.img" % download_image_name
    #save_image(data, file_name)


def fake_download_image(download_image_name):
    pass


def attach_floating_ip(floating_ip, instance):
    nova.servers.add_floating_ip(instance, floating_ip)


def provide_volume(volume_name):
    volume = cinder.volumes.create(size=10, display_name=volume_name)

    while volume.status != "available":
        try:
            print "[*] Volume status: " + volume.status
            volume = cinder.volumes.get(volume.id)
            time.sleep(5)
        except Exception as e:
            print e
            print "[*] Exception getting volume status"
    return volume


def clean_snapshots(snapshot_name):
    for snapshot in cinder.volume_snapshots.findall(
            display_name=snapshot_name):
        print "[*] Deleting existed snapshot: " + snapshot_name
        print snapshot.__dict__
        print snapshot.id
        cinder.volume_snapshots.delete(snapshot)
        while snapshot.status not in ["available", "error"]:
            try:
                print "[*] Snapshot status: " + snapshot.status
                time.sleep(5)
                snapshot = cinder.volume_snapshots.get(snapshot.id)
            except Exception as e:
                print "[*] Exception getting snapshot status"


def clean_snapshots2(snapshot_name):
    for snapshot in cinder.volume_snapshots.findall(
            display_name=snapshot_name):
        print "[*] Deleting existed snapshot: " + snapshot_name
        print snapshot.__dict__
        print snapshot.id
        cinder.volume_snapshots.delete(snapshot)
        while snapshot.status not in ["available", "error"]:
            try:
                print "[*] Snapshot status: " + snapshot.status
                time.sleep(5)
                snapshot = cinder.volume_snapshots.get(snapshot.id)
            except Exception as e:
                print "[*] Exception getting snapshot status"


def clean_volumes(volume_name):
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
                time.sleep(5)
                volume = cinder.volumes.get(volume.id)
            except Exception as e:
                print "[*] Exception getting volume status"
        cinder.volumes.delete(volume)


def clean_instances(instance_name):
    for server in nova.servers.findall(name=instance_name):
        print "[*] Deleting existed server: " + instance_name
        nova.servers.delete(server)
        print server.status


def provide_snapshot(volume, snapshot_name):
    snapshot = cinder.volume_snapshots.create(volume_id="2298cc66-5cf9-4dcd-9201-2fe19612ff4c",
                                              display_name=snapshot_name)

    while snapshot.status != "available":
        try:
            print "[*] Snapshot status: " + snapshot.status
            snapshot = cinder.volume_snapshots.get(snapshot.id)
            time.sleep(5)
        except Exception as e:
            print e
    return snapshot


def do_copy_volume(snapshot):
    volume = cinder.volumes.create(size=10, snapshot_id=snapshot.id)

    while volume.status != "available":
        try:
            print "[*] Volume copy status: " + volume.status
            volume = cinder.volumes.get(volume.id)
            time.sleep(5)
        except Exception as e:
            print e
            print "[*] Exception getting volume status"
    return volume


def fake_make_glance_image(image_volume_name, copy_volume):
    pass


def make_glance_image(image_volume_name, copy_volume):
    cinder.volumes.upload_to_image(copy_volume, False, image_volume_name,
                                   "bare", "raw")



# flow = lf.Flow("nova-demo", retry=retry.Times(5)).add(
#     FunctorTask(provide_snapshot_name, provides='snapshot_name'),
#     FunctorTask(provide_image_id, provides='image_id'),
#     FunctorTask(provide_image_volume_name, provides='image_volume_name'),
#     FunctorTask(provide_volume_name, provides='volume_name'),
#     FunctorTask(provide_mountpoint, provides='mountpoint'),
#     FunctorTask(provide_key_name, provides='key_name'),
#     FunctorTask(provide_floating_ip, provides='floating_ip'),
#     FunctorTask(provide_download_image_name,
#                 provides='download_image_name'),
#     FunctorTask(provide_instance_name, provides='instance_name'),
#     FunctorTask(clean_snapshots),
#     FunctorTask(clean_volumes),
#     FunctorTask(clean_instances),
#     FunctorTask(provide_instance, provides='instance'),
#     FunctorTask(attach_floating_ip),
#     FunctorTask(provide_volume, provides='volume'),
#     FunctorTask(provide_snapshot, provides='snapshot'),
#     FunctorTask(do_copy_volume, provides='copy_volume'),
#     FunctorTask(fake_make_glance_image),
#     # FunctorTask(download_image)),
#     FunctorTask(clean_snapshots2),
#     FunctorTask(fake_download_image))

spec = {
    "snapshot_name": 'cinder-demo-snapshot'
}

# engine = taskflow.engines.load(flow, store={'spec': spec.copy()})
# engine.notifier.register(ANY, flow_watch)
# engine.task_notifier.register(ANY, task_watch)
#
# engine.run()

# snapshot = cinder.volume_snapshots.create(volume_id="2298cc66-5cf9-4dcd-9201-2fe19612ff4c",
#                                               display_name="123", force = True)

iter = download_image("82e3efcd-50b2-4527-bee4-08f234d8df0c")
for el in iter:
    print len(el)
