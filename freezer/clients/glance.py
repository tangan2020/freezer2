import os
from glanceclient.v1 import client as glclient
from glanceclient.shell import OpenStackImagesShell
from freezer.utils import OpenstackOptions


class Bunch:
    def __init__(self, **kwds):
        self.__dict__.update(kwds)

    def __getattr__(self, item):
        return self.__dict__.get(item)


def glance(backup_opt_dict):
    options = OpenstackOptions.create_from_dict(os.environ)

    endpoint, token = OpenStackImagesShell()._get_endpoint_and_token(
        Bunch(os_username=options.user_name,
              os_password=options.password,
              os_tenant_name=options.tenant_name,
              os_auth_url=options.auth_url,
              os_region_name=options.region_name,
              force_auth=True))

    backup_opt_dict.glance = glclient.Client(endpoint=endpoint, token=token)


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
