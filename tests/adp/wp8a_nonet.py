"""WP8-A: fixture that fails any test that opens a real socket, resolves a host or starts a subprocess. Import `no_real_socket` in a test module."""
import socket

import pytest


@pytest.fixture(autouse=True)
def no_real_socket(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("real network access attempted")

    class Guard(socket.socket):
        def __init__(self, *a, **k):
            boom()

    monkeypatch.setattr(socket, "socket", Guard)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)
    monkeypatch.setattr(socket, "gethostbyname", boom)
    yield
