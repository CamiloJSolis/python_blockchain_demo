# Python Blockchain Demo

A small educational blockchain implementation built with Python and Flask. It demonstrates core blockchain concepts including SHA-256 hashing, proof-of-work mining, pending transactions, balances, node registration, block broadcasting, and longest-chain consensus.

> **Educational use only:** This project is not a production cryptocurrency or a security-hardened blockchain. It has no authentication, signatures, persistence, or peer-to-peer transaction validation.

## Features

- SHA-256 block hashes
- Configurable proof-of-work mining difficulty
- Genesis block and mining rewards
- Pending transaction queue
- Address balance calculation
- Flask JSON API
- Node registration and block/transaction broadcasting
- Longest valid chain conflict resolution
- Basic blockchain validation and tampering detection

## Requirements

- Python 3.10 or newer
- Flask
- Requests
- Pytest (for the test suite)

## Installation

```bash
git clone https://github.com/CamiloJSolis/python_blockchain_demo.git
cd python_blockchain_demo
python -m venv .venv
source .venv/bin/activate
pip install flask requests pytest
```

## Run a Node

Start a node on the default port (`5000`):

```bash
cd src
python main.py
```

Use a custom port:

```bash
cd src
python main.py --port 5001
```

Open `http://localhost:5000` for the landing page and quick links.

## API

### Create a transaction

```bash
curl -X POST http://localhost:5000/transactions/new \
  -H "Content-Type: application/json" \
  -d '{"from_address":"alice","to_address":"bob","amount":25}'
```

### Mine pending transactions

```bash
curl "http://localhost:5000/mine?miner_address=miner1"
```

Mining includes the miner reward and all pending transactions in a new block.

### View the chain

```bash
curl http://localhost:5000/chain
```

### Check a balance

```bash
curl http://localhost:5000/balance/alice
```

### Register nodes

```bash
curl -X POST http://localhost:5000/nodes/register \
  -H "Content-Type: application/json" \
  -d '{"nodes":["http://localhost:5001"]}'
```

### Resolve consensus

```bash
curl http://localhost:5000/nodes/resolve
```

## Run the Tests

From the project root:

```bash
PYTHONPATH=src python -m pytest -q
```

The suite covers block creation, chain validation, tampering detection, transactions, balances, and program flow.

## Project Structure

```text
src/
  block.py        # Blocks and blockchain manager
  main.py         # Flask server entry point
  network.py      # HTTP API routes
  transaction.py  # Transaction model
  validation.py   # Blockchain validation helper

tests/
  test_blockchain_manager.py
  test_integration_block_validation.py
  test_program_flow.py
```

## How It Works

1. A genesis block initializes the chain.
2. Transactions are collected in a pending transaction pool.
3. Mining creates a block containing the pending transactions and a reward for the miner.
4. Proof-of-work increments a nonce until the block hash starts with the configured number of zeroes.
5. Registered nodes receive newly mined blocks and broadcast transactions.
6. Calling the consensus endpoint compares longer chains and replaces the local chain only when a valid chain is found.
