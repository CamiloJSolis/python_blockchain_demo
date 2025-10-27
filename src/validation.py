def is_bc_valid(self):
    # Validate the blockchain
    for i in range(len(self.chain)): # Check all, including genesis
        # Check if the current block's hash is correct
        if i > 0 and self.chain[i].prior_hash != self.chain[i-1].hash:
            return False
        if self.chain[i].hash != self.chain[i].create_hash():
            return False
        if self.chain[i].hash[:self.difficulty] != '0' * self.difficulty:
            return False
    return True