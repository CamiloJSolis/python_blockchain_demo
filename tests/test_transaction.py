import pytest
from src.transaction import Transaction

@pytest.fixture
def sample_tx():
    return Transaction('alice', 'bob', 10.5)

def test_transaction_init(sample_tx):
    """Test instantiation and float conversion."""
    assert sample_tx.from_address == 'alice'
    assert sample_tx.to_address == 'bob'
    assert sample_tx.amount == 10.5

def test_reward_transaction():
    """Test None from_address for mining reward."""
    reward_tx = Transaction(None, 'miner', 100)
    assert reward_tx.from_address is None
    assert reward_tx.amount == 100.0

def test_serialization_roundtrip(sample_tx):
    """Test to_dict/from_dict."""
    data = sample_tx.to_dict()
    restored = Transaction.from_dict(data)
    assert restored.from_address == sample_tx.from_address
    assert restored.amount == sample_tx.amount