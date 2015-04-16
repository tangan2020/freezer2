from cinderclient.v1 import client as ciclient
import os
import time
from freezer.utils import OpenstackOptions
import logging


def cinder(backup_opt_dict):
    options = OpenstackOptions.create_from_dict(os.environ)

    backup_opt_dict.cinder = ciclient.Client(
        username=options.user_name,
        api_key=options.password,
        project_id=options.tenant_name,
        auth_url=options.auth_url,
        region_name=options.region_name,
        insecure=backup_opt_dict.insecure,
        service_type="volume")


def provide_snapshot(backup_dict, volume, snapshot_name):
    cinder = backup_dict.cinder
    snapshot = cinder.volume_snapshots.create(volume_id=volume.id,
                                              display_name=snapshot_name,
                                              force=True)

    while snapshot.status != "available":
        try:
            logging.info("[*] Snapshot status: " + snapshot.status)
            snapshot = cinder.volume_snapshots.get(snapshot.id)
            time.sleep(5)
        except Exception as e:
            logging.info(e)
    return snapshot


def provide_volume(backup_dict, volume_name):
    volume = backup_dict.cinder.volumes.create(size=10,
                                               display_name=volume_name)

    while volume.status != "available":
        try:
            logging.info("[*] Volume status: " + volume.status)
            volume = backup_dict.cinder.volumes.get(volume.id)
            time.sleep(5)
        except Exception as e:
            logging.info(e)
            logging.info("[*] Exception getting volume status")
    return volume


def do_copy_volume(backup_dict, snapshot):
    volume = backup_dict.cinder.volumes.create(
        size=snapshot.size,
        snapshot_id=snapshot.id)

    while volume.status != "available":
        try:
            logging.info("[*] Volume copy status: " + volume.status)
            volume = backup_dict.cinder.volumes.get(volume.id)
            time.sleep(5)
        except Exception as e:
            logging.info(e)
            logging.info("[*] Exception getting volume status")
    return volume


def make_glance_image(backup_dict, image_volume_name, copy_volume):
    volumes = backup_dict.cinder.volumes
    return volumes.upload_to_image(volume=copy_volume,
                                   force=True,
                                   image_name=image_volume_name,
                                   container_format="bare",
                                   disk_format="raw")


def clean_snapshot(backup_dict, snapshot):
    logging.info("[*] Deleting existed snapshot: " + snapshot.id)
    backup_dict.cinder.volume_snapshots.delete(snapshot)


def download_image(backup_dict, image):
    return backup_dict.glance.images.data(image)


def get_image_stream_from_image_id(backup_dict, image_id):
    return download_image(backup_dict, backup_dict.glance.images.get(image_id))
