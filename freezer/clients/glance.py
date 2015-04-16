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


class FileLikeObject:
    def __init__(self, stream):
        self.stream = stream
        self.reminder = ""

    def __len__(self):
        return len(self.stream)

    def read(self, chunksize):
        if len(self.reminder) > chunksize:
            result = self.reminder[:chunksize]
            self.reminder = self.reminder[chunksize:]
            return result
        else:
            self.reminder += next(self.stream)
            if self.reminder < chunksize:
                self.reminder = []
                return self.reminder
            else:
                result = self.reminder[:chunksize]
                self.reminder = self.reminder[chunksize:]
                return result
