import pytest
import time
from src.block import BlockChainManager, Block
from src.transaction import Transaction
from src.validation import is_bc_valid

@pytest.fixture
def blockchain():
    return BlockChainManager()

def test_is_bc_valid_initial(blockchain):
    """Test empty chain (just genesis) is valid."""
    assert is_bc_valid(blockchain)

def test_is_bc_valid_after_mining(blockchain):
    """Test after adding mined block."""
    tx = Transaction('genesis_miner', 'alice', 50)
    blockchain.pending_transactions = [tx]
    blockchain.mine_pending_transactions('miner')
    assert is_bc_valid(blockchain)

def test_is_bc_valid_invalid_prior_hash(blockchain):
    """Test prior_hash mismatch."""
    bad_block = Block(time.time(), [], 'invalid_hash')
    bad_block.nonce = 1
    bad_block.hash = bad_block.create_hash()
    bad_block.mine_block(4)  # Ensure difficulty
    blockchain.chain.append(bad_block)
    assert not is_bc_valid(blockchain)

def test_is_bc_valid_invalid_hash(blockchain):
    """Test self-hash mismatch."""
    tx = Transaction('genesis_miner', 'alice', 10)
    new_block = Block(time.time(), [tx], blockchain.get_last_block().hash)
    new_block.mine_block(4)
    new_block.hash = 'tampered'  # Invalidate
    blockchain.chain.append(new_block)
    assert not is_bc_valid(blockchain)

def test_is_bc_valid_wrong_difficulty(blockchain):
    """Test hash doesn't meet difficulty."""
    tx = Transaction('genesis_miner', 'alice', 10)
    new_block = Block(time.time(), [tx], blockchain.get_last_block().hash)
    new_block.nonce = 0  # No mining
    new_block.hash = new_block.create_hash()
    blockchain.chain.append(new_block)
    assert not is_bc_valid(blockchain)