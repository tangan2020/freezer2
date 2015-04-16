import os
from novaclient.v2 import client as noclient


nova = noclient.Client(username=os.environ['OS_USERNAME'],
                  api_key=os.environ['OS_PASSWORD'],
                  project_id=os.environ['OS_TENANT_NAME'],
                  auth_url=os.environ['OS_AUTH_URL'],
                  region_name=os.environ['OS_REGION_NAME'])