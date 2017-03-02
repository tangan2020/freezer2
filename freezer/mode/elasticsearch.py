from freezer.mode import mode
from freezer.utils import config
import elasticsearch


class ElasticsearchMode(mode.Mode):
    """
    Execute an Elasticsearch backup using the snapshot
    mechanism available.
    """

    @property
    def name(self):
        return "elasticsearch"

    @property
    def version(self):
        return "1.0"

    def release(self):
        if not self.released:
            pass


    def prepare(self):
        self.released = False
        pass


    def __init__(self, conf):
        """

        :param conf:
        """
        try:
            import elasticsearch
        except ImportError:
            raise ImportError('Please install Elasticsearch module')

        self.host = conf.es_host
        self.es = elasticsearch.Elasticsearch(hosts=self.host)
        self.snapshot = conf.es_snasphot  # default freezer_timestamp
        self.path = conf.path_to_backup

    def create_snapshot_repository(self):
        """
        Before any snapshot or restore operation can be performed,
        a snapshot repository should be registered
        :return:
        """
        repository_desc = {
            'type': 'fs',
            'location': self.path,
            'compress': True,
            'max_snapshot_bytes_per_sec': '50mb',
            'max_restore_bytes_per_sec': '50mb'
        }
        try:
            return self.es.snapshot.create_repository(repository=self.snapshot,
                                                      body=repository_desc)
        except elasticsearch.TransportError as error:
            raise elasticsearch.TransportError(error.message)


    def delete_snapshot_repository(self, repository):
        """

        :param repository:
        :return:
        """
        try:
            self.es.snapshot.delete_repository(repository=repository)
        except elasticsearch.TransportError as error:
            raise elasticsearch.TransportError(error.message)


    def create_snapshot(self, indices):
        """

        :param indices: list of indices
        :return:
        """
        repository = self.create_snapshot_repository()
        indices_to_backup = {
            "indices": indices
        }
        try:
            self.es.snapshot.create(repository=repository,
                                    snapshot=self.snapshot,
                                    body=indices_to_backup)
        except elasticsearch.TransportError as error:
            raise elasticsearch.TransportError(error.message)

    def delete_snapshot(self, repository, snapshot):
        try:
            self.es.snapshot.delete(repository=repository,
                                    snapshot=snapshot)

        except elasticsearch.TransportError as error:
            raise elasticsearch.TransportError(error.message)
