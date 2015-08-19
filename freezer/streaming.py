import multiprocessing
import threading
import time
import logging


class Envelope(object):
    STATUS_GO = 2
    STATUS_FINISH = 1

    @staticmethod
    def go(payload):
        return Envelope.STATUS_GO, payload

    @staticmethod
    def finish(payload=None):
        return Envelope.STATUS_FINISH, payload


class QueuedThread(threading.Thread):
    STATUS_OK = 1
    STATUS_FAIL = 2

    def __init__(self, target, info_queue, stop_queue,
                 data_queue, args=(), kwargs=None):
        """
            :type args: collections.Iterable
            :type kwargs: dict
            :type target: () -> ()
            :type info_queue: multiprocessing.Queue
            :type stop_queue: multiprocessing.Queue
            :type data_queue: multiprocessing.Queue
            """
        self.args = args
        kwargs = kwargs or {}
        kwargs["data_queue"] = data_queue
        kwargs["stop_queue"] = stop_queue
        self.info_queue = info_queue
        super(QueuedThread, self).__init__(target=target, args=args,
                                           kwargs=kwargs)

    def run(self):
        try:
            super(QueuedThread, self).run()
            self.info_queue.put({self.STATUS_OK, "OK"})
        except Exception as e:
            self.info_queue.put({self.STATUS_FAIL, e})


def stop_thread(data_queue, stop_queue):
    while data_queue.empty() and stop_queue.empty():
        time.sleep(1)
    return data_queue.empty()


def stream(read_function, read_function_kwargs,
           write_function, write_function_kwargs, queue_size=20):
    """
    :param queue_size:
    :type queue_size: int
    :return:
    """
    data_queue = multiprocessing.Queue(maxsize=queue_size)
    info_queue = multiprocessing.Queue(maxsize=queue_size)
    stop_queue = multiprocessing.Queue(maxsize=queue_size)
    read_stream = QueuedThread(read_function, info_queue, stop_queue,
                               data_queue, kwargs=read_function_kwargs)
    write_stream = QueuedThread(write_function, info_queue, stop_queue,
                                data_queue, kwargs=write_function_kwargs)
    read_stream.daemon = True
    write_stream.daemon = True
    read_stream.start()
    write_stream.start()
    read_stream.join()
    write_stream.join()
    failed = 0
    success = 0
    while failed != 0 or success != 2:
        (status, message) = info_queue.get()
        if status == failed:
            failed += 1
            logging.exception(message)
            stop_queue.put(1)
        else:
            success += 1
