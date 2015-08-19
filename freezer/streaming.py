import multiprocessing
import threading


class Envelope(object):
    STATUS_GO = 2
    STATUS_FINISH = 1

    @staticmethod
    def go(payload):
        return Envelope.STATUS_GO, payload

    @staticmethod
    def finish(payload=None):
        return Envelope.STATUS_FINISH, payload


class Thread:
    def __init__(self, function, args=(), kwargs=None):
        """
        :type args: collections.Iterable
        :type kwargs: dict
        :type function: () -> ()
        """
        self.function = function
        self.args = args
        self.kwargs = kwargs or {}

    def invoke(self, queue):
        kwargs = self.kwargs
        kwargs["queue"] = queue
        return threading.Thread(target=self.function, args=self.args,
                                kwargs=kwargs)


def stream(read_process, write_process, queue_size=2):
    """
    :param read_process: freezer.streaming.Process
    :type read_process:
    :param write_process:
    :type write_process: freezer.streaming.Process
    :param queue_size:
    :type queue_size: int
    :return:
    """
    queue = multiprocessing.Queue(maxsize=queue_size)
    read_stream = read_process.invoke(queue)
    write_stream = write_process.invoke(queue)
    read_stream.daemon = True
    write_stream.daemon = True
    read_stream.start()
    write_stream.start()
    read_stream.join()
    write_stream.join()
    # if read_stream.exitcode or write_stream:
    #     raise Exception('Communication error')
