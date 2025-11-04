import pytest
from src.network import app, blockchain  # Global blockchain

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client
    # Reset global blockchain after test to avoid state bleed
    blockchain.__init__()

def test_home_endpoint(client):
    """Test root route."""
    rv = client.get('/')
    assert rv.status_code == 200
    assert b'Blockchain Network Node' in rv.data
    assert b'Current chain length: 1' in rv.data  # Genesis

def test_mine_endpoint(client):
    """Test /mine adds block."""
    rv = client.get('/mine?miner_address=tester')
    assert rv.status_code == 200
    data = rv.get_json()
    assert data['message'] == 'New Block Forged'
    assert 'hash' in data
    assert len(blockchain.chain) == 2  # Added one

def test_new_transaction_valid(client):
    """Test /transactions/new with valid data."""
    data = {'from_address': 'genesis_miner', 'to_address': 'alice', 'amount': 10}
    rv = client.post('/transactions/new', json=data)
    assert rv.status_code == 201
    assert len(blockchain.pending_transactions) == 1
    # Mine to confirm
    client.get('/mine?miner_address=miner')
    assert blockchain.get_balance_of_address('alice') == 10

def test_new_transaction_invalid_amount(client):
    """Test amount validation."""
    data = {'from_address': 'a', 'to_address': 'b', 'amount': -1}
    rv = client.post('/transactions/new', json=data)
    assert rv.status_code == 400
    assert b'Amount must be positive' in rv.data

def test_add_transaction_duplicate(client):
    """Test /transactions/add ignores duplicates."""
    data = {'from_address': 'genesis_miner', 'to_address': 'b', 'amount': 5}  # Change 'a' to 'genesis_miner'
    # Add first
    rv = client.post('/transactions/add', json=data)
    assert rv.status_code == 201  # Add: Expect success (balance ok)
    assert len(blockchain.pending_transactions) == 1
    # Duplicate
    rv = client.post('/transactions/add', json=data)
    assert rv.status_code == 200
    assert len(blockchain.pending_transactions) == 1  # Still one

def test_full_chain_endpoint(client):
    """Test /chain returns serialized chain."""
    rv = client.get('/chain')
    assert rv.status_code == 200
    data = rv.get_json()
    assert 'chain' in data
    assert len(data['chain']) == 1  # Genesis
    assert 'hash' in data['chain'][0]

def test_balance_endpoint(client):
    """Test /balance/<address>."""
    rv = client.get('/balance/genesis_miner')
    assert rv.status_code == 200
    data = rv.get_json()
    assert data['balance'] == 100.0

def test_register_nodes(client):
    """Test /nodes/register."""
    nodes = ['http://127.0.0.1:5001']
    rv = client.post('/nodes/register', json={'nodes': nodes})
    assert rv.status_code == 201
    assert len(blockchain.nodes) == 1
    assert 'http://127.0.0.1:5001' in blockchain.nodes

def test_consensus_resolve(client):
    """Test /nodes/resolve (no replacement without nodes)."""
    rv = client.get('/nodes/resolve')
    assert rv.status_code == 200
    data = rv.get_json()
    assert data['message'] == 'Our chain is authoritative'