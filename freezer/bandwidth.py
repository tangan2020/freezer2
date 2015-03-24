import socket
from time import time, sleep
 

def monkeypath_socket_bandwidth(download_bytes_per_sec, upload_bytes_per_sec):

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
            length = len(buf)
            if download_bytes_per_sec < 1 or length <= 1:  # avoid throttling very small packets
                return buf
            end = time()
            gap = length / float(download_bytes_per_sec)
            expected_end = start + gap
            if expected_end > end:  # only sleep if recv was quicker than expected
                sleep(expected_end - end)
            return buf

        def sendall(self, *args):
            start = time()
            res = int(self._wrappedsock.send(*args))
            if upload_bytes_per_sec < 1 or res <= 5:
                # avoid throttling small packets
                return res
            end = time()

            exp_duration = res / float(download_bytes_per_sec)
            exp_end = start + exp_duration
            if exp_end > end:
                gap = exp_end - end
                sleep(gap)
            #print 'SEND res: %s' %
            return res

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
