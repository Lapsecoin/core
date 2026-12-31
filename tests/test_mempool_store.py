"""Snapshot file behavior independent of node startup and pool validation."""

import pytest

import mempool_store
import tx


def test_path_for_preserves_dots_in_relative_database_name(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    database = tmp_path / "data" / "chain.local.db"
    assert mempool_store.path_for("data/chain.local.db") == str(
        database.with_name("chain.local_mempool.json")
    )


def test_recovered_flag_follows_the_transaction_after_sorting(tmp_path):
    path = mempool_store.path_for(tmp_path / "chain.db")
    ordinary = {"nonce": 1, "outputs": [{"to": "a", "amount": 10}]}
    recovered = {"nonce": 2, "outputs": [{"to": "b", "amount": 20}]}
    records = [(ordinary, 20.5), (recovered, 10.25)]

    assert mempool_store.save(path, records, recovered={tx.tx_hash(recovered)}) == 2
    assert mempool_store.load(path) == [(recovered, 10.25), (ordinary, 20.5)]
    assert mempool_store.load(path, with_recovered=True) == [
        (recovered, 10.25, True),
        (ordinary, 20.5, False),
    ]


@pytest.mark.parametrize("damaged", [b'{"version":1,"txs":[', b"\xff\xfe"])
def test_load_preserves_damaged_bytes_and_allows_a_fresh_snapshot(tmp_path, damaged):
    snapshot = tmp_path / "chain_mempool.json"
    snapshot.write_bytes(damaged)

    assert mempool_store.load(str(snapshot), with_recovered=True) == []
    assert not snapshot.exists()
    backup = tmp_path / "chain_mempool.json.bad"
    assert backup.read_bytes() == damaged

    assert mempool_store.save(str(snapshot), []) == 0
    assert mempool_store.load(str(snapshot)) == []
    assert backup.read_bytes() == damaged
