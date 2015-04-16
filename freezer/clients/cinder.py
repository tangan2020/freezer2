from cinderclient.v1 import client as ciclient
import os
import time
from glance import glance

cinder = ciclient.Client(username=os.environ['OS_USERNAME'],
                  api_key=os.environ['OS_PASSWORD'],
                  project_id=os.environ['OS_TENANT_NAME'],
                  auth_url=os.environ['OS_AUTH_URL'],
                  region_name=os.environ['OS_REGION_NAME'],
                  service_type="volume")


def provide_snapshot(volume, snapshot_name):
    snapshot = cinder.volume_snapshots.create(volume_id=volume.id,
                                              display_name=snapshot_name,
                                              force=True)

    while snapshot.status != "available":
        try:
            print "[*] Snapshot status: " + snapshot.status
            snapshot = cinder.volume_snapshots.get(snapshot.id)
            time.sleep(5)
        except Exception as e:
            print e
    return snapshot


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


def do_copy_volume(snapshot):
    volume = cinder.volumes.create(
        size=snapshot.size,
        snapshot_id=snapshot.id)

    while volume.status != "available":
        try:
            print "[*] Volume copy status: " + volume.status
            volume = cinder.volumes.get(volume.id)
            time.sleep(5)
        except Exception as e:
            print e
            print "[*] Exception getting volume status"
    return volume


def make_glance_image(image_volumen_name, copy_volume):
    return cinder.volumes.upload_to_image(copy_volume, True,
                                   image_volumen_name, "bare", "raw")


def clean_snapshot(snapshot):
    print "[*] Deleting existed snapshot: " + snapshot.id
    cinder.volume_snapshots.delete(snapshot)


def download_image(image):
    return glance.images.data(image)


def download_image_zip(image):
    data = glance.images.data(image)
    print len(data)
    i = 0
    import zlib
    compress_obj = zlib.compressobj(9)
    for chunk in data:

        res = compress_obj.compress(chunk)
        if len(res) > 0:
            i += 1
            print "Chunk: %s" % i
            yield res

    reminder = compress_obj.flush()
    if reminder:
        yield reminder

    #file_name = "%s.img" % download_image_name
    #save_image(data, file_name)


def get_image_stream(volume_id):
    volume = cinder.volumes.get(volume_id)
    snapshot = provide_snapshot(volume,
                                "backup_snapshot_for_volume_%s" % volume_id)
    copy_volume = do_copy_volume(snapshot)
    image = make_glance_image("name", copy_volume)
    # image = glance.images.get("a6fb9539-ebb7-4e52-b7e8-26dd53c91711")
    return download_image(image)


def get_image_stream_from_image_id(image_id):
    return download_image(glance.images.get(image_id))

#
# print cinder.volumes.list()
# stream = get_image_stream("a6fb9539-ebb7-4e52-b7e8-26dd53c91711")
# image = glance.images.get("a6fb9539-ebb7-4e52-b7e8-26dd53c91711")
# print image.__dict__
# print image.size
# stream = download_image(image)
#
# class Bunch:
#     def __init__(self, **kwds):
#         self.__dict__.update(kwds)
#
#     def __getattr__(self, item):
#         return self.__dict__.get(item)
#
# backup_dict = Bunch(
#     upload_limit=-1,
#     download_limit=-1,
#     dry_run=False,
#     auth_version=2,
#     insecure=True,
#     container_segments="freezer_container_huj_segments",
#     container="freezer_container_huj")
#
# backup_dict = swift.get_client(backup_dict)
# #
# # swift.add_stream(backup_dict, stream, "1234")
# sw_connector = backup_dict.sw_connector
#
# image_id = glance.images.create()
# glance.images.update(image_id, data=FileLikeObject(stream))
