import socket
from time import time, sleep


def monkeypatch_socket_bandwidth(download_bytes_per_sec, upload_bytes_per_sec):

    class ThrottledSocket(object):
        def __init__(self, wrappedsock):
            self.__dict__['_wrappedsock'] = wrappedsock

        def __getattr__(self, attr):
            return getattr(self._wrappedsock, attr)

        def __setattr__(self, attr, value):
            return setattr(self._wrappedsock, attr, value)

        def recv(self, *args):
            start = time()
            buf = self._wrappedsock.recv(*args)
            if download_bytes_per_sec > 1:
                end = time()
                exp_duration = float(len(buf)) / download_bytes_per_sec
                expected_end = start + exp_duration
                if expected_end > end:
                    sleep(expected_end - end)
            return buf

        def sendall(self, *args):
            start = time()
            res = self._wrappedsock.send(*args)
            if upload_bytes_per_sec > 1:
                end = time()
                exp_duration = float(res) / download_bytes_per_sec
                expected_end = start + exp_duration
                if expected_end > end:
                    sleep(expected_end - end)

        def makefile(self, mode='r', bufsize=-1):
            """makefile([mode[, bufsize]]) -> file object
            Return a regular file object corresponding to the socket.  The mode
            and bufsize arguments are as for the built-in open() function.

            File object wraps this socket, not the underlying socket
            implementation.
            """
            return socket._fileobject(self, mode, bufsize)

    def make_throttled_socket(*args, **kwargs):
        """
        Create a wrapped _realsocket that throttles received data
        """
        return ThrottledSocket(socket._realsocket(*args, **kwargs))

    """
    Monkey patch socket to ensure that all new sockets created are throttled.
    """
    socket.socket = make_throttled_socket
    socket.SocketType = ThrottledSocket
