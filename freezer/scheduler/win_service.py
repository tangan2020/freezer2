class FreezerSvc(object):

    def __init__(self):
        pass

    @staticmethod
    def setup_logging():
        raise NotImplementedError()

    @staticmethod
    def handle_program_exit():
        raise NotImplementedError()

    @staticmethod
    def handle_relad():
        raise NotImplementedError()

    @property
    def signal_map(self):
        raise NotImplementedError()

    @property
    def pid_name(self):
        raise NotImplementedError()

    @property
    def pid(self):
        raise NotImplementedError()

    @property
    def jobs_file(self):
        raise NotImplementedError()

    def start(self):
        raise NotImplementedError()

    def stop(self):
        raise NotImplementedError()

    def status(self):
        raise NotImplementedError()

    def reload(self):
        raise NotImplementedError()
