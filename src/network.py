from flask import Flask, jsonify, request
from block import BlockChainManager, Block
from transaction import Transaction
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
app = Flask(__name__)
blockchain = BlockChainManager()

PORT = 5000
@app.route('/', methods=['GET'])
def home():
    # Root route: Simple landing page for the blockchain network
    chain_length = len(blockchain.chain)
    node_count = len(blockchain.nodes)
    return f"""
    <html>
        <head><title>Blockchain Demo Network</title></head>
        <body>
            <h1>Blockchain Network Node</h1>
            <p>Server running successfully.</p>
            <ul>
                <li>Current chain length: {chain_length}</li>
                <li>Registered nodes: {node_count}</li>
                <li><a href="/chain">View full chain (JSON)</a></li>
                <li><a href="/mine">Mine a new block</a></li>
                <li><a href="/balance/YOUR_ADDRESS">Check balance (replace YOUR_ADDRESS)</a></li>
                <li><a href="/nodes/resolve">Resolve consensus</a></li>
            </ul>
            <p><small>Debug mode: {app.debug} | Port: {PORT}</small></p>
        </body>
    </html>
    """, 200

@app.route('/mine', methods=['GET'])
def mine():
    # Mine a new block and broadcast it
    try:
        miner_address = request.args.get('miner_address', 'miner-address')
        blockchain.mine_pending_transactions('miner-address')
        last_block = blockchain.get_last_block()
        response = {
            'message': 'New Block Forged',
            'index': len(blockchain.chain) -1,
            'transactions': [tx.to_dict() for tx in last_block.transactions],
            'hash': last_block.hash,
            'miner_address': miner_address
        }
        logger.info(f"Mined block: {last_block.hash}")
        return jsonify(response), 200
    except Exception as ex:
        logger.error(f"Error mining block: {ex}")
        return jsonify({'error': 'Failed to mine block'}), 500


@app.route('/transactions/new', methods=['POST'])
def new_transaction():
    """Create a new transaction and broadcast it."""
    try:
        values = request.get_json()
        if not values:
            return jsonify({'error': 'No JSON payload provided'}), 400
        if not isinstance(values, dict):
            return jsonify({'error': 'Invalid JSON payload (must be object)'}), 400
        required = ['from_address', 'to_address', 'amount']
        if not all(k in values for k in required):
            return jsonify({'error': f'Missing required fields: {set(required) - set(values.keys())}'}), 400

        # Force amount to float for safety
        try:
            amount = float(values['amount'])
            if amount <= 0:
                return jsonify({'error': 'Amount must be positive'}), 400
        except (ValueError, TypeError):
            return jsonify({'error': 'Amount must be a valid number'}), 400

        transaction = Transaction(values['from_address'], values['to_address'], amount)

        blockchain.create_transaction(transaction)
        logger.info(f"New transaction created successfully: {transaction}")
        response = {'message': f'Transaction will be added to Block {len(blockchain.chain)}'}
        return jsonify(response), 201
    except ValueError as e:
        logger.error(f"Validation error in transaction: {e}")
        return jsonify({'error': 'Invalid transaction data'}), 400
    except Exception as e:
        logger.error(f"Unexpected error creating transaction: {type(e).__name__}: {e}")
        return jsonify({'error': 'Failed to create transaction'}), 400


@app.route('/transactions/add', methods=['POST'])
def add_transaction():
    """Receive a broadcasted transaction from another node."""
    try:
        values = request.get_json()
        if not values:
            return jsonify({'error': 'No JSON payload provided'}), 400
        if not isinstance(values, dict):
            return jsonify({'error': 'Invalid JSON payload (must be object)'}), 400
        required = ['from_address', 'to_address', 'amount']
        if not all(k in values for k in required):
            return jsonify({'error': f'Missing required fields: {set(required) - set(values.keys())}'}), 400

        # Force amount to float for safety
        try:
            amount = float(values['amount'])
            if amount <= 0:
                return jsonify({'error': 'Amount must be positive'}), 400
        except (ValueError, TypeError):
            return jsonify({'error': 'Amount must be a valid number'}), 400

        transaction = Transaction(values['from_address'], values['to_address'], amount)

        # Check for duplicates
        if any(tx.to_dict() == transaction.to_dict() for tx in blockchain.pending_transactions):
            logger.info(f"Duplicate transaction ignored: {transaction}")
            return jsonify({'message': 'Transaction already pending'}), 200

        blockchain.pending_transactions.append(transaction)
        logger.info(f"Received and added broadcasted transaction: {transaction}")
        return jsonify({'message': 'Transaction added'}), 201
    except ValueError as e:
        logger.error(f"Validation error in add transaction: {e}")
        return jsonify({'error': 'Invalid transaction data'}), 400
    except Exception as e:
        logger.error(f"Unexpected error adding transaction: {type(e).__name__}: {e}")
        return jsonify({'error': 'Failed to add transaction'}), 400

@app.route('/chain', methods=['GET'])
def full_chain():
    # Return the full blockchain
    try:
        response = {
            'chain': blockchain.chain_dict,
            'length': len(blockchain.chain)
        }
        return jsonify(response), 200
    except Exception as ex:
        logger.error(f"Error retrieving chain: {ex}")
        return jsonify({'error': 'Failed to retrieve chain'}), 500

@app.route('/balance/<address>', methods=['GET'])
def get_balance(address):
    # Get balance for an address
    try:
        balance = blockchain.get_balance_of_address(address)
        return jsonify({'address': address, 'balance': balance}), 200
    except Exception as ex:
        logger.error(f"Error getting balance for {address}: {ex}")
        return jsonify({'error': 'Failed to get balance'}), 400

@app.route('/nodes/register', methods=['POST'])
def register_nodes():
    # Register new nodes
    try:
        values = request.get_json()
        nodes = values.get('nodes')
        if not nodes:
            return jsonify({'error': 'Please, supply a valid list of nodes'}), 400
        for node in nodes:
            blockchain.register_node(node)
        response = {
            'message': 'New nodes have been added',
            'total_nodes': list(blockchain.nodes)
        }
        logger.info(f"Registered nodes: {nodes}")
        return jsonify(response), 201
    except Exception as ex:
        logger.error(f"Error registering nodes: {ex}")
        return jsonify({'error': 'Failed to register node'}), 400

@app.route('/nodes/resolve', methods=['GET'])
def consensus():
    # Resolve conflicts using longest valid chain
    try:
        replaced = blockchain.resolve_conflicts()
        response = {
            'message': 'Our chain was replaced' if replaced else 'Our chain is authoritative',
            'chain': [block.to_dict() for block in blockchain.chain]
        }
        logger.info(f"Consensus resolved, chain replaced: {replaced}")
        return jsonify(response), 200
    except Exception as ex:
        logger.error(f"Error resolving conflicts: {ex}")
        return jsonify({'error': 'Failed to resolve consensus'}), 500

@app.route('/nodes/add_block', methods=['POST'])
def add_block():
    # Receive and validate a block from another node
    try:
        values = request.get_json()
        if not isinstance(values, dict):
            return jsonify({'error': 'Invalid JSON payload'}), 400
        required = ['timestamp', 'transactions', 'prior_hash', 'nonce', 'hash']
        if not all(k in values for k in required):
            return jsonify({'error': 'Missing values'}), 400
        block = Block.from_dict(values)
        if block.prior_hash != blockchain.get_last_block().hash:
            return jsonify({'error': 'Invalid block (wrong prior hash)'}), 400
        if not blockchain.is_bc_valid_for_chain(blockchain.chain + [block]):
            return jsonify({'error': 'Invalid block (validation failed)'}), 400
        blockchain.chain.append(block)
        logger.info(f"Added block: {block.hash}")
        return jsonify({'message': 'Block added'}), 201
    except Exception as ex:
        logger.error(f"Error adding block: {ex}")
        return jsonify({'error': 'Failed to add block'}), 400

if __name__ == '__main__':
    from argparse import ArgumentParser
    parser = ArgumentParser()
    parser.add_argument('-p', '--port', default=5000, type=int, help='Port to listen on')
    args = parser.parse_args()
    PORT = args.port
    app.run(host='0.0.0.0', port=args.port, debug=True)