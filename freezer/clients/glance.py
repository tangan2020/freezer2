import os
from glanceclient.v1 import client as glclient
from glanceclient.v1 import shell as glshell
from glanceclient.shell import OpenStackImagesShell


class Bunch:
    def __init__(self, **kwds):
        self.__dict__.update(kwds)

    def __getattr__(self, item):
        return self.__dict__.get(item)


endpoint, token = OpenStackImagesShell()._get_endpoint_and_token(
    Bunch(os_username=os.environ['OS_USERNAME'],
          os_password=os.environ['OS_PASSWORD'],
          os_tenant_name=os.environ['OS_TENANT_NAME'],
          os_auth_url=os.environ['OS_AUTH_URL'],
          os_region_name=os.environ['OS_REGION_NAME']),
    force_auth=True
)

glance = glclient.Client(endpoint=endpoint, token=token)
glance_shell = glshell