import pytest
import time
import json
import hashlib
from src.block import Block
from src.transaction import Transaction

@pytest.fixture
def sample_block():
    """Basic unmined block."""
    reward_tx = Transaction(None, 'genesis_miner', 100)
    return Block(time.time(), [reward_tx], "0")

def test_block_init(sample_block):
    """Test Block instantiation."""
    assert isinstance(sample_block.timestamp, float)
    assert len(sample_block.transactions) == 1
    assert sample_block.prior_hash == "0"
    assert sample_block.nonce == 0
    assert sample_block.hash == sample_block.create_hash()

def test_create_hash(sample_block):
    """Test deterministic hash with JSON serialization."""
    block_data = {
        'timestamp': sample_block.timestamp,
        'transactions': [tx.to_dict() for tx in sample_block.transactions],
        'prior_hash': sample_block.prior_hash,
        'nonce': sample_block.nonce,
    }
    expected = hashlib.sha256(json.dumps(block_data, sort_keys=True).encode()).hexdigest()
    assert sample_block.hash == expected

def test_mine_block(sample_block):
    """Test mining increases nonce and hash starts with zeros."""
    difficulty = 2  # Low for test speed
    original_nonce = sample_block.nonce
    sample_block.mine_block(difficulty)
    assert sample_block.nonce > original_nonce
    assert sample_block.hash.startswith('0' * difficulty)
    # Verify hash updated correctly
    assert sample_block.hash == sample_block.create_hash()

def test_tamper_invalidates_hash(sample_block):
    """Tampering changes hash (key for validation fixes)."""
    original_hash = sample_block.hash
    sample_block.transactions[0].amount = 999  # Tamper
    new_hash = sample_block.create_hash()
    assert new_hash != original_hash
    sample_block.hash = new_hash  # Update, but prior blocks won't match

def test_block_serialization_roundtrip():
    """Test to_dict/from_dict roundtrip."""
    tx = Transaction('alice', 'bob', 10.5)
    block = Block(time.time(), [tx], 'abc123')
    block.nonce = 42
    block.mine_block(1)  # Set a hash
    data = block.to_dict()
    restored = Block.from_dict(data)
    assert restored.timestamp == block.timestamp
    assert restored.prior_hash == block.prior_hash
    assert restored.nonce == block.nonce
    assert restored.hash == block.hash
    assert len(restored.transactions) == 1
    assert restored.transactions[0].amount == 10.5