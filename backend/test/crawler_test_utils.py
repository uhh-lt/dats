import socket
from typing import Any

import pytest

# the addresses the names of the crawler tests resolve to
CRAWLER_HOSTS = {
    "news.example": "93.184.215.14",
    "intranet.example": "10.0.0.5",
    "localhost": "127.0.0.1",
}


def resolve_crawler_hosts(monkeypatch: pytest.MonkeyPatch) -> None:
    """Name resolution without DNS: the names of `CRAWLER_HOSTS` resolve to
    their address, an IP address resolves to itself (in any form the C library
    reads, e.g. "2130706433" is 127.0.0.1), and every other name cannot be
    resolved."""
    resolve = socket.getaddrinfo

    def fake_getaddrinfo(host: str, port: Any, *args: Any, **kwargs: Any) -> Any:
        return resolve(CRAWLER_HOSTS.get(host, host), port, flags=socket.AI_NUMERICHOST)

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
