import hashlib
import json
import time

from backend.voting_system.models import Block

class BlockchainCore:
    def __init__(self):
        self.difficulty = 4
    
    def sha256_hash(self, data):
        return hashlib.sha256(data.encode()).hexdigest()
    
    def proof_of_work(self, last_proof):
        proof = 0
        while not self.valid_proof(last_proof, proof):
            proof += 1
        return proof
    
    def valid_proof(self, last_proof, proof):
        guess = f'{last_proof}{proof}'.encode()
        guess_hash = hashlib.sha256(guess).hexdigest()
        return guess_hash[:self.difficulty] == "0" * self.difficulty
    # In models.py, add to Blockchain class:
    
    def is_chain_valid(self):
    
    for i in range(1, len(self.blocks)):
        current_block = Block.objects.get(block_hash=self.blocks[i]['hash'])
        previous_block = Block.objects.get(block_hash=self.blocks[i-1]['hash'])
        
        if current_block.previous_hash != previous_block.block_hash:
            return False
        if current_block.block_hash != current_block.calculate_hash():
            return False
    return True