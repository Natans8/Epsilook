"""Reading the start of a file the install does not hold.

A head read is a request to somebody else's service, and a full walk makes
thousands of them, so what is pinned here is that each is made once.
"""

import struct
import zlib
from collections.abc import Mapping
from pathlib import Path
from typing import cast

import pytest

from epsilon_storage import HEAD_CAP, EpsilonStorage
from pack.sources.casc import Storage

KEY = bytes(range(16))
FID = 18_000_001


def container(body: bytes) -> bytes:
    """A container holding one compressed chunk, the shape the service sends."""
    return b"BLTE" + struct.pack(">I", 0) + b"Z" + zlib.compress(body)


class FakeCdn:
    """Addresses that only have to be distinct."""

    def data_url(self, name: str) -> str:
        return f"service/{name}"


class FakeService:
    """A service that answers with fixed bytes and counts the asking."""

    def __init__(self, cache: Path, answer: bytes) -> None:
        self.cache = cache
        self.cdn = FakeCdn()
        self.answer = answer
        self.asked: list[tuple[str, str]] = []

    def _get(self, url: str, headers: Mapping[str, str]) -> bytes:
        self.asked.append((url, headers["Range"]))
        return self.answer


def opened(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, service: FakeService) -> EpsilonStorage:
    """The storage over an install that holds nothing."""
    storage = EpsilonStorage(tmp_path, remote=cast(Storage, service))
    monkeypatch.setattr(storage, "_keys", {FID: KEY})
    monkeypatch.setattr(storage.local, "read", lambda _key: None)
    return storage


def test_a_head_is_asked_for_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A later route, and a later run, read what the first one fetched."""
    service = FakeService(tmp_path, container(b"the start"))
    assert opened(tmp_path, monkeypatch, service).read_head(FID) == b"the start"
    assert opened(tmp_path, monkeypatch, service).read_head(FID) == b"the start"
    assert service.asked == [(f"service/{KEY.hex()}", f"bytes=0-{HEAD_CAP - 1}")]


def test_a_container_already_fetched_whole_is_not_asked_for(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    service = FakeService(tmp_path, b"")
    (tmp_path / f"{KEY.hex()}.blte").write_bytes(container(b"all of it"))
    assert opened(tmp_path, monkeypatch, service).read_head(FID) == b"all of it"
    assert service.asked == []


def test_an_answer_that_is_no_container_is_not_kept(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An error page kept under a content key would name nothing for good."""
    service = FakeService(tmp_path, b"<html>")
    storage = opened(tmp_path, monkeypatch, service)
    assert not storage.read_head(FID)
    assert not storage.read_head(FID)
    assert len(service.asked) == 2


def test_a_wider_head_is_not_answered_by_a_narrower_one(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    service = FakeService(tmp_path, container(b"the start"))
    storage = opened(tmp_path, monkeypatch, service)
    storage.read_head(FID, 64)
    storage.read_head(FID, 128)
    assert [spread for _, spread in service.asked] == ["bytes=0-63", "bytes=0-127"]
