"""The transport is IPv4 only (AF_INET sockets). Nothing that reaches an
address decision may depend on whether the host also has working IPv6."""
import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import discovery as discovery_mod
from peerpool import PeerPool, is_routable_peer_addr, public_ipv4


def test_public_ipv4_accepts_only_a_public_ipv4():
    assert public_ipv4("8.8.8.8\n") == "8.8.8.8"
    for bad in ("2606:4700:4700::1111", "::1", "10.0.0.1", "127.0.0.1",
                "100.64.1.1", "example.com", "", None, "<html>"):
        assert public_ipv4(bad) is None


def test_ipv6_peers_are_never_routable_or_admitted():
    assert is_routable_peer_addr("8.8.8.8:8333")
    assert not is_routable_peer_addr("2606:4700:4700::1111:8333")
    assert not PeerPool().add("2606:4700:4700::1111:8333")


def _discovery():
    udp = MagicMock()
    udp.our_external_addr = None
    udp._local_ips = frozenset()
    return discovery_mod.Discovery(udp, MagicMock(), "a" * 64, 8333, "addr")


def _reply(text):
    return MagicMock(status_code=200, text=text)


def test_fallback_ip_skips_an_ipv6_answer():
    d = _discovery()
    answers = iter([_reply("2606:4700:4700::1111"), _reply("1.2.3.4\n")])
    with patch("requests.get", side_effect=lambda *a, **k: next(answers)):
        assert d._fallback_ip() == "1.2.3.4"


def test_fallback_ip_is_none_when_every_answer_is_ipv6():
    d = _discovery()
    with patch("requests.get", return_value=_reply("2606:4700:4700::1111")):
        assert d._fallback_ip() is None
        d._seed_external_addr()
    assert d.udp.our_external_addr is None


def test_echo_urls_are_ipv4_endpoints():
    assert "https://api.ipify.org" not in discovery_mod.IP_ECHO_URLS
    assert "https://icanhazip.com" not in discovery_mod.IP_ECHO_URLS
