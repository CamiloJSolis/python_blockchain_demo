import pytest
import time
from src.block import BlockChainManager, Block
from src.transaction import Transaction
from src.validation import is_bc_valid  # Standalone func

@pytest.fixture
def blockchain():
    """Fresh BlockChainManager with mined genesis."""
    bc = BlockChainManager()
    # Genesis already mined in init
    assert len(bc.chain) == 1
    assert bc.chain[0].hash.startswith('0' * bc.difficulty)
    return bc

def test_genesis_block(blockchain):
    """Test genesis creation and mining."""
    genesis = blockchain.chain[0]
    assert genesis.prior_hash == "0"
    assert len(genesis.transactions) == 1
    assert genesis.transactions[0].to_address == 'genesis_miner'
    assert genesis.transactions[0].amount == 100
    assert is_bc_valid(blockchain)  # Valid chain

def test_add_pending_transaction_valid(blockchain):
    """Test adding tx with sufficient balance (from mining reward)."""
    # Genesis miner has 100
    tx = Transaction('genesis_miner', 'alice', 50)
    blockchain.add_pending_transaction(tx)
    assert len(blockchain.pending_transactions) == 1
    assert blockchain.pending_transactions[0].amount == 50

def test_add_pending_transaction_insufficient_balance(blockchain):
    """Test balance check fails."""
    tx = Transaction('unknown', 'alice', 1)  # Balance 0
    with pytest.raises(ValueError, match="Insufficient balance"):
        blockchain.add_pending_transaction(tx)

def test_mine_pending_transactions(blockchain):
    """Test mining clears pending and adds reward."""
    tx1 = Transaction('genesis_miner', 'alice', 20)
    tx2 = Transaction('genesis_miner', 'bob', 30)
    blockchain.pending_transactions = [tx1, tx2]  # Direct set for test
    miner = 'new_miner'
    original_length = len(blockchain.chain)
    blockchain.mine_pending_transactions(miner)
    assert len(blockchain.chain) == original_length + 1
    assert len(blockchain.pending_transactions) == 0
    last_block = blockchain.chain[-1]
    assert len(last_block.transactions) == 3  # Reward + 2 txs
    assert last_block.transactions[0].to_address == miner
    assert last_block.hash.startswith('0' * blockchain.difficulty)
    # Balance updates
    assert blockchain.get_balance_of_address('alice') == 20
    assert blockchain.get_balance_of_address('bob') == 30
    assert blockchain.get_balance_of_address('new_miner') == 100

def test_get_balance(blockchain):
    """Test balance calculation across chain."""
    # Genesis: +100 to genesis_miner
    assert blockchain.get_balance_of_address('genesis_miner') == 100
    assert blockchain.get_balance_of_address('unknown') == 0

def test_chain_validation_tamper(blockchain):
    """Test validation detects tampering."""
    # Add a valid block first
    tx = Transaction('genesis_miner', 'alice', 10)
    blockchain.pending_transactions = [tx]
    blockchain.mine_pending_transactions('miner')
    assert is_bc_valid(blockchain)  # Valid before
    # Tamper last block
    blockchain.chain[-1].transactions[0].amount = 999
    blockchain.chain[-1].hash = blockchain.chain[-1].create_hash()  # Rehash, but prev won't match
    assert not is_bc_valid(blockchain)

def test_remove_confirmed_transactions(blockchain):
    """Test removal after mining (uses JSON str comparison)."""
    pending = [Transaction('a', 'b', 1), Transaction('c', 'd', 2)]
    blockchain.pending_transactions = pending
    confirmed_block = Block(time.time(), pending[:1], blockchain.get_last_block().hash)  # First tx confirmed
    blockchain.remove_confirmed_transactions(confirmed_block)
    assert len(blockchain.pending_transactions) == 1
    assert blockchain.pending_transactions[0].amount == 2  # Second remains