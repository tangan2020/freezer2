from bandwidth import monkeypatch_bandwidth
from utils import Bunch
import logging


class ClientManager:
    def __init__(self, options, insecure,
                 download_bytes_per_sec, upload_bytes_per_sec,
                 swift_auth_version, dry_run):
        """
        Creates manager of connections to swift, nova, glance and cinder
        :param options: OpenstackOptions
        :param insecure:
        :param download_bytes_per_sec: information about bandwidth throttling
        :param upload_bytes_per_sec: information about bandwidth throttling
        :param swift_auth_version:
        :param dry_run:
        :return:
        """
        self.options = options
        self.download_bytes_per_sec = download_bytes_per_sec
        self.upload_bytes_per_sec = upload_bytes_per_sec
        self.insecure = insecure
        self.swift_auth_version = swift_auth_version
        self.dry_run = dry_run
        self.cinder = None
        self.swift = None
        self.glance = None
        self.nova = None

    def _monkey_patch(self):
        monkeypatch_bandwidth(self.download_bytes_per_sec,
                              self.upload_bytes_per_sec)

    def get_cinder(self):
        if not self.cinder:
            self.create_cinder()
        return self.cinder

    def get_swift(self):
        if not self.swift:
            self.create_swift()
        return self.swift

    def get_glance(self):
        if not self.glance:
            self.create_glance()
        return self.glance

    def get_nova(self):
        if not self.nova:
            self.create_nova()
        return self.nova

    def create_cinder(self):
        """
        Creates client for cinder and caches it
        :return:
        """
        from cinderclient.v1 import client
        self._monkey_patch()
        options = self.options
        logging.info("[*] Creation of cinder client")
        self.cinder = client.Client(
            username=options.user_name,
            api_key=options.password,
            project_id=options.tenant_name,
            auth_url=options.auth_url,
            region_name=options.region_name,
            insecure=self.insecure,
            service_type="volume")
        return self.cinder

    def create_swift(self):
        """
        Creates client for swift and caches it
        :return:
        """
        import swiftclient
        self._monkey_patch()
        options = self.options
        logging.info("[*] Creation of swift client")

        self.swift = swiftclient.client.Connection(
            authurl=options.auth_url,
            user=options.user_name, key=options.password,
            tenant_name=options.tenant_name,
            os_options=options.os_options,
            auth_version=self.swift_auth_version,
            insecure=self.insecure, retries=6)

        if self.dry_run:
            self.swift = DryRunSwiftclientConnectionWrapper(self.swift)
        return self.swift

    def create_glance(self):
        """
        Creates client for glance and caches it
        :return:
        """
        from glanceclient.v1 import client
        from glanceclient.shell import OpenStackImagesShell

        self._monkey_patch()
        options = self.options

        logging.info("[*] Creation of glance client")

        endpoint, token = OpenStackImagesShell()._get_endpoint_and_token(
            Bunch(os_username=options.user_name,
                  os_password=options.password,
                  os_tenant_name=options.tenant_name,
                  os_auth_url=options.auth_url,
                  os_region_name=options.region_name,
                  force_auth=False))

        self.glance = client.Client(endpoint=endpoint, token=token)
        return self.glance

    def create_nova(self):
        """
        Creates client for nova and caches it
        :return:
        """
        from novaclient.v2 import client

        self._monkey_patch()
        options = self.options
        logging.info("[*] Creation of nova client")

        self.nova = client.Client(
            username=options.user_name,
            api_key=options.password,
            project_id=options.tenant_name,
            auth_url=options.auth_url,
            region_name=options.region_name,
            insecure=self.insecure)

        return self.nova


class DryRunSwiftclientConnectionWrapper:
    def __init__(self, sw_connector):
        self.sw_connector = sw_connector
        self.get_object = sw_connector.get_object
        self.get_account = sw_connector.get_account
        self.get_container = sw_connector.get_container
        self.head_object = sw_connector.head_object
        self.put_object = self.dummy
        self.put_container = self.dummy
        self.delete_object = self.dummy

    def dummy(self, *args, **kwargs):
        pass
