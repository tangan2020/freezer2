"""
(c) Copyright 2014,2015 Hewlett-Packard Development Company, L.P.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

This product includes cryptographic software written by Eric Young
(eay@cryptsoft.com). This product includes software written by Tim
Hudson (tjh@cryptsoft.com).
========================================================================

Freezer general utils functions
"""
import multiprocessing
import threading
import logging
from fcntl import fcntl, F_GETFL, F_SETFL
from os import O_NONBLOCK
import Queue


class PostMan:
    def __init__(self, data_queue, stop_queue):
        self.data_queue = data_queue
        self.stop_queue = stop_queue

    def finish(self):
        self._put(Envelope.finish())

    def put(self, block):
        self._put(Envelope.go(block))

    def _put(self, message):
        while True:
            try:
                if not self.stop_queue.empty():
                    raise Exception("Forced stop")
                self.data_queue.put(message, timeout=1)
                break
            except Queue.Full:
                pass

    def messages(self):
        status = Envelope.STATUS_GO
        while status == Envelope.STATUS_GO:
            try:
                if not self.stop_queue.empty():
                    raise Exception("Forced stop")
                status, msg = self.data_queue.get(timeout=1)
                if status == Envelope.STATUS_GO:
                    yield msg
            except Queue.Empty:
                pass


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
        kwargs["postman"] = PostMan(data_queue, stop_queue)
        self.info_queue = info_queue
        super(QueuedThread, self).__init__(target=target, args=args,
                                           kwargs=kwargs)

    def run(self):
        try:
            super(QueuedThread, self).run()
            self.info_queue.put((self.STATUS_OK, "OK"))
        except Exception as e:
            self.info_queue.put((self.STATUS_FAIL, e))


def non_block(blocking_stream):
    flags = fcntl(blocking_stream, F_GETFL)
    fcntl(blocking_stream, F_SETFL, flags | O_NONBLOCK)


def stream(read_function, read_function_kwargs,
           write_function, write_function_kwargs, queue_size=10):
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
    failed = 0
    success = 0
    while failed == 0 and success != 2:
        (status, message) = info_queue.get()
        if status == QueuedThread.STATUS_FAIL:
            failed += 1
            logging.exception(message)
            stop_queue.put(1)
        else:
            success += 1
