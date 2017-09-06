# (c) Copyright 2015-2017 Hewlett-Packard Development Company, L.P.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from freezer.mode import mode
from freezer.utils import config


class PostgresqlMode(mode.Mode):
    """
    Execute a PostgreSQL DB backup. currently only backup with lvm snapshots
    are supported. This mean, just before the lvm snap vol is created,
    a CHECKPOINT is beeing creating. It is important to have the available in
    backup_args.postgresql_conf the file where the database host, name, user,
    password and port are set.
    """

    @property
    def name(self):
        return "postgresql"

    @property
    def version(self):
        return "1.0"

    def release(self):
        pass

    def prepare(self):
        self.released = False
        self.cursor = self.postgresql_db_inst.cursor()
        self.cursor.execute('CHECKPOINT')
        self.postgresql_db_inst.commit()

    def __init__(self, conf):
        try:
            import psycopg2 as PostgreSQL
        except ImportError:
            raise ImportError('Please install Psycopg2 module')

        with open(conf.postgresql_conf, 'r') as postgresql_file_fd:
            parsed_config = config.ini_parse(postgresql_file_fd)
        # Initialize the DB object and connect to the db according to
        # the db postgresql backup file config
        self.released = False
        try:
            self.postgresql_db_inst = PostgreSQL.connect(
                host=parsed_config.get("host", False),
                port=int(parsed_config.get("port", 3306)),
                user=parsed_config.get("user", False),
                password=parsed_config.get("password", False),
                database='postgres')
            self.cursor = None
        except Exception as error:
            raise Exception('postgresql: {0}'.format(error))
