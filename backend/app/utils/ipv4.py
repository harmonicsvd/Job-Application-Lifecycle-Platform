import os
import socket

_applied = False


def force_ipv4():
    """Force IPv4-only DNS resolution when FORCE_IPV4 env var is set.

    Workaround for networks with broken IPv6 routing, where googleapiclient
    hangs on connect. Call once at process start, before any HTTP clients.
    """
    global _applied
    if _applied or not os.getenv("FORCE_IPV4"):
        return
    _orig_getaddrinfo = socket.getaddrinfo

    def _ipv4_only_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
        return _orig_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)

    socket.getaddrinfo = _ipv4_only_getaddrinfo
    _applied = True
