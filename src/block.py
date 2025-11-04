import hashlib
import time
import json
from urllib.parse import urlparse
import requests

from .transaction import Transaction
from .validation import is_bc_valid
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Block:
    def __init__(self, timestamp, transactions, prior_hash=''):
        self.timestamp = timestamp  # The time the block was created
        self.transactions = transactions  # The actual transfer data
        self.prior_hash = prior_hash  # The hash of the previous block
        self.nonce = 0  # Initialize nonce to zero before creating the block
        self.hash = self.create_hash()  # The hash of the current block

    def create_hash(self):
        # Return the SHA-256 hash of the block
        block_string = json.dumps({
            'timestamp': self.timestamp,
            'transactions': [tx.to_dict() for tx in self.transactions],
            'prior_hash': self.prior_hash,
            'nonce': self.nonce,
        }, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()

    def mine_block(self, difficulty):
        # Mine block by finding a hash with required leading zeros
        target = '0' * difficulty
        while self.hash[:difficulty] != target:
            self.nonce += 1
            self.hash = self.create_hash()
            if self.nonce % 10000 == 0:
                logger.debug(f"Mining.. Current nonce: {self.nonce}, Current hash: {self.hash}")

    def to_dict(self):
        # Serialize block to dict for JSON
        return {
            'timestamp': self.timestamp,
            'transactions': [tx.to_dict() for tx in self.transactions],
            'prior_hash': self.prior_hash,
            'nonce': self.nonce,
            'hash': self.hash
        }

    @classmethod
    def from_dict(cls, data):
        # Deserialize dict to Block
        block = cls(data['timestamp'], [], data['prior_hash'])
        block.nonce = data['nonce']
        block.hash = data['hash']
        block.transactions = [Transaction.from_dict(tx) for tx in data['transactions']]
        return block


class BlockChainManager:
    def __init__(self):
        self.difficulty = 4  # Set the mining difficulty (number of leading zeros required in the hash)
        self.pending_transactions = []  # List to hold pending transactions
        self.mining_reward = 100  # Set mining reward for miners
        self.nodes = set()  # Set of other node URLs for P2P
        self.chain = [self.create_genesis_block()]  # Initialize the blockchain with the genesis block
        self.chain[0].mine_block(self.difficulty)

    def create_genesis_block(self):
        # Create the first block in the chain with fixed parameters
        reward_tx = Transaction(None, 'genesis_miner', self.mining_reward)
        return Block(time.time(), [reward_tx], "0")

    def get_last_block(self):
        # Return the last block in the chain
        return self.chain[-1]

    def add_block(self, new_block):
        # Add a block after mining
        new_block.prior_hash = self.get_last_block().hash
        new_block.mine_block(self.difficulty)  # Mine the block before adding it to the chain
        self.chain.append(new_block)  # Append the new block to the chain
        logger.info(f"Added new block: {new_block.hash}")

    def mine_pending_transactions(self, mining_reward_address):
        # Mine pending transactions into a new block
        reward_tx = Transaction(None, mining_reward_address, self.mining_reward)
        block = Block(time.time(), [reward_tx] + self.pending_transactions, self.get_last_block().hash)
        block.mine_block(self.difficulty)
        self.chain.append(block) # Add the newly mined block to the chain
        self.remove_confirmed_transactions(block)
        self.pending_transactions = []  # Reset the list of pending transactions and add a transaction to the reward winner
        self.broadcast_block(block) # Broadcast the new block to other nodes

    def broadcast_block(self, block):
        # Send new block to all connected nodes
        block_data = block.to_dict()
        failed_nodes = []
        for node in self.nodes:
            try:
                response = requests.post(f"{node}/nodes/add_block", json=block_data)
                response.raise_for_status()
                logger.info(f"Broadcast block to {node}: Success")
            except requests.exceptions.RequestException as ex:
                logger.error(f"Failed to broadcast block to {node}: {ex}")
                failed_nodes.append(node)
        for node in failed_nodes:
            self.nodes.discard(node)

    def create_transaction(self, transaction):
        self.add_pending_transaction(transaction)
        self.broadcast_transaction(transaction)
        logger.info(f"Created transaction: {transaction}")

    def broadcast_transaction(self, transaction):
    # Broadcast transaction to all nodes
        tx_data = transaction.to_dict()
        failed_nodes = []
        for node in self.nodes:
            for attempt in range(2):  # Retry once
                try:
                    response = requests.post(f"{node}/transactions/add", json=tx_data, timeout=5)
                    response.raise_for_status()
                    logger.info(f"Broadcast transaction to {node}: Success (attempt {attempt + 1})")
                    break
                except requests.exceptions.RequestException as e:
                    logger.error(f"Failed to broadcast transaction to {node} (attempt {attempt + 1}): {e}")
                    if attempt == 1:
                        failed_nodes.append(node)
        for node in failed_nodes:
            self.nodes.discard(node)
            logger.warning(f"Discarded unresponsive node: {node}")
        if failed_nodes:
            logger.error(f"Transaction broadcast failed for {len(failed_nodes)} nodes")

    def get_balance_of_address(self, address):
        # Calculate balance for an address
        balance = 0
        for block in self.chain:
            for transaction in block.transactions:
                if transaction.from_address == address:
                    balance -= transaction.amount
                if transaction.to_address == address:
                    balance += transaction.amount
        return balance

    def is_bc_valid(self):
        # Validate the blockchain
        return is_bc_valid(self)

    def register_node(self, address):
        # Add a new node to the network
        parsed_url = urlparse(address)
        node_url = parsed_url.scheme + "://" + parsed_url.netloc
        self.nodes.add(node_url)
        logger.info(f"Registered node: {node_url}")

    def resolve_conflicts(self):
        """Consensus: Replace chain with longest valid chain."""
        new_chain = None
        max_length = len(self.chain)
        failed_nodes = []

        for node in self.nodes:
            for attempt in range(2):
                try:
                    response = requests.get(f"{node}/chain", timeout=5)
                    response.raise_for_status()
                    data = response.json()
                    length = data['length']
                    chain_data = data['chain']
                    candidate_chain = []
                    for block_data in chain_data:
                        try:
                            candidate_block = Block.from_dict(block_data)
                            candidate_chain.append(candidate_block)
                        except Exception as e:
                            logger.error(f"Deserialization error for block from {node}: {e}")
                            raise  # Re-raise to fail this node
                    if length > max_length and self.is_bc_valid_for_chain(candidate_chain):
                        max_length = length
                        new_chain = candidate_chain
                        logger.info(f"Found longer chain from {node}: {length} blocks")
                    break
                except requests.exceptions.RequestException as e:
                    logger.error(f"Failed to fetch chain from {node} (attempt {attempt + 1}): {e}")
                    if attempt == 1:
                        failed_nodes.append(node)
                except Exception as e:
                    logger.error(f"Unexpected error in resolve from {node}: {e}")
                    failed_nodes.append(node)
                    break

        for node in failed_nodes:
            self.nodes.discard(node)

        if new_chain:
            self.chain = new_chain
            self.remove_confirmed_transactions()
            logger.info("Chain replaced with longer valid chain")
            return True
        return False

    def is_bc_valid_for_chain(self, chain):
        for i in range(len(chain)):  # Check all, including genesis
            if i > 0 and chain[i].prior_hash != chain[i - 1].hash:
                return False
            if chain[i].hash != chain[i].create_hash():
                return False
            if chain[i].hash[:self.difficulty] != '0' * self.difficulty:
                return False
        return True

    def add_pending_transaction(self, transaction):
        if transaction.from_address is not None:
            current_balance = self.get_balance_of_address(transaction.from_address)
            pending_out = sum(tx.amount for tx in self.pending_transactions if tx.from_address == transaction.from_address)
            if current_balance - pending_out < transaction.amount:
                raise ValueError("Insufficient balance")
            self.pending_transactions.append(transaction)

    def remove_confirmed_transactions(self, new_block=None):
        if new_block:
            confirmed_tx = {json.dumps(tx.to_dict(), sort_keys=True) for tx in new_block.transactions}
            self.pending_transactions = [tx for tx in self.pending_transactions if
                                         json.dumps(tx.to_dict(), sort_keys=True) not in confirmed_tx]
        else:  # For full chain replace, scan entire chain
            all_confirmed = set()
            for block in self.chain:
                for tx in block.transactions:
                    all_confirmed.add(json.dumps(tx.to_dict(), sort_keys=True))
            self.pending_transactions = [tx for tx in self.pending_transactions if json.dumps(tx.to_dict(), sort_keys=True) not in all_confirmed]

    @property
    def chain_dict(self):
        # Serialize chain for JSON
        return [block.to_dict() for block in self.chain]