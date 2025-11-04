import logging

logger = logging.getLogger(__name__)

class Transaction:
    def __init__(self, from_address, to_address, amount):
        self.from_address = from_address
        self.to_address = to_address
        self.amount = float(amount)
        logger.debug(f"Created transaction: {self}")

    def __repr__(self):
        return f"Transaction(from: {self.from_address}, to: {self.to_address}, amount: {self.amount})"

    def to_dict(self):
        # Serialize transaction to dict for JSON
        return {
            'from_address': self.from_address,
            'to_address': self.to_address,
            'amount': self.amount,
        }

    @classmethod
    def from_dict(cls, data):
        # Deserialize transaction from dict for JSON
        return cls(data['from_address'], data['to_address'], data['amount'])