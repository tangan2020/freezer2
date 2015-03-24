import socket
from time import time, sleep


def monkeypatch_socket_bandwidth(download_bytes_per_sec, upload_bytes_per_sec):
    """
        Monkey patch socket to ensure that all
        new sockets created are throttled.
    """

    class ThrottledSocket(object):
        def __init__(self, wrappedsock):
            self.__dict__['_wrappedsock'] = wrappedsock

        def __getattr__(self, attr):
            return getattr(self._wrappedsock, attr)

        def __setattr__(self, attr, value):
            return setattr(self._wrappedsock, attr, value)

        @staticmethod
        def _sleep(transmitted, limit, start_time):
            if limit > 1:
                end = time()
                exp_duration = float(transmitted) / limit
                expected_end = start_time + exp_duration
                if expected_end > end:
                    sleep(expected_end - end)

        def recv(self, *args):
            start = time()
            buf = self._wrappedsock.recv(*args)
            ThrottledSocket._sleep(len(buf), download_bytes_per_sec, start)
            return buf

        def sendall(self, *args):
            start = time()
            res = self._wrappedsock.send(*args)
            ThrottledSocket._sleep(res, upload_bytes_per_sec, start)

        def makefile(self, mode='r', bufsize=-1):
            return socket._fileobject(self, mode, bufsize)

    def make_throttled_socket(*args, **kwargs):
        return ThrottledSocket(socket._realsocket(*args, **kwargs))

    socket.socket = make_throttled_socket
    socket.SocketType = ThrottledSocket
