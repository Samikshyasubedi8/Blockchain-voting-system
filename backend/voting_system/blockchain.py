import hashlib
import json
import time
import uuid
from datetime import datetime

class BlockchainCore:
    def __init__(self):
        self.difficulty = 4
    
    def sha256_hash(self, data):
        """Generate SHA-256 hash of data"""
        return hashlib.sha256(data.encode()).hexdigest()
    
    def proof_of_work(self, last_proof):
        """Proof of Work algorithm"""
        proof = 0
        while not self.valid_proof(last_proof, proof):
            proof += 1
        return proof
    
    def valid_proof(self, last_proof, proof):
        """Validate proof of work"""
        guess = f'{last_proof}{proof}'.encode()
        guess_hash = hashlib.sha256(guess).hexdigest()
        return guess_hash[:self.difficulty] == "0" * self.difficulty
    
    def create_genesis_block(self, blockchain):
        """Create the genesis block"""
        from .models import Block
        
        genesis_block = Block.objects.create(
            index=0,
            timestamp=time.time(),
            transactions=[],
            proof=100,
            previous_hash='0',
            block_hash=''
        )
        genesis_block.block_hash = genesis_block.calculate_hash()
        genesis_block.save()
        
        blockchain.blocks.append({
            'index': genesis_block.index,
            'hash': genesis_block.block_hash,
            'timestamp': genesis_block.timestamp,
            'transactions': genesis_block.transactions,
            'proof': genesis_block.proof,
            'previous_hash': genesis_block.previous_hash
        })
        blockchain.save()
        return genesis_block
    
    def add_block(self, blockchain, transactions=None):
        """Add a new block to the blockchain"""
        from .models import Block
        
        if transactions is None:
            transactions = blockchain.pending_transactions.copy()
        
        # Get last block
        if not blockchain.blocks:
            return self.create_genesis_block(blockchain)
        
        last_block_data = blockchain.blocks[-1]
        last_block = Block.objects.get(block_hash=last_block_data['hash'])
        last_proof = last_block.proof
        
        # Mine new block
        proof = self.proof_of_work(last_proof)
        previous_hash = last_block.block_hash
        
        # Create block
        block = Block.objects.create(
            index=len(blockchain.blocks),
            timestamp=time.time(),
            transactions=transactions,
            proof=proof,
            previous_hash=previous_hash,
            block_hash=''
        )
        
        block.block_hash = block.calculate_hash()
        block.save()
        
        # Add to blockchain
        blockchain.blocks.append({
            'index': block.index,
            'hash': block.block_hash,
            'timestamp': block.timestamp,
            'transactions': block.transactions,
            'proof': block.proof,
            'previous_hash': block.previous_hash
        })
        
        blockchain.pending_transactions = []
        blockchain.total_votes += len(transactions)
        blockchain.save()
        
        return block
    
    # ========== THIS IS THE add_transaction METHOD ==========
    def add_transaction(self, blockchain, voter_id, candidate_id, election_id, encrypted_vote):
        """Add a transaction to pending transactions"""
        transaction = {
            'transaction_id': str(uuid.uuid4()),
            'voter_id': str(voter_id),
            'candidate_id': str(candidate_id),
            'election_id': str(election_id),
            'encrypted_vote': encrypted_vote,
            'timestamp': time.time(),
            'vote_hash': self.sha256_hash(f"{voter_id}{candidate_id}{election_id}{time.time()}")
        }
        blockchain.pending_transactions.append(transaction)
        blockchain.save()
        return transaction
    # ========================================================
    
    def mine(self, blockchain):
        """Mine pending transactions"""
        if not blockchain.blocks:
            self.create_genesis_block(blockchain)
        
        return self.add_block(blockchain)
    
    def is_chain_valid(self, blockchain):
        """Validate the entire blockchain"""
        from .models import Block
        
        for i in range(1, len(blockchain.blocks)):
            try:
                current_block = Block.objects.get(block_hash=blockchain.blocks[i]['hash'])
                previous_block = Block.objects.get(block_hash=blockchain.blocks[i-1]['hash'])
                
                if current_block.previous_hash != previous_block.block_hash:
                    return False
                if current_block.block_hash != current_block.calculate_hash():
                    return False
            except Block.DoesNotExist:
                return False
        return True
    
    def get_transaction(self, blockchain, transaction_hash):
        """Get a transaction by its hash"""
        for block_data in blockchain.blocks:
            from .models import Block
            block = Block.objects.get(block_hash=block_data['hash'])
            for transaction in block.transactions:
                if transaction.get('vote_hash') == transaction_hash or transaction.get('transaction_id') == transaction_hash:
                    return transaction
        return None
    
    def get_blocks(self, blockchain):
        """Get all blocks"""
        from .models import Block
        
        blocks = []
        for block_data in blockchain.blocks:
            block = Block.objects.get(block_hash=block_data['hash'])
            blocks.append({
                'index': block.index,
                'hash': block.block_hash,
                'previous_hash': block.previous_hash,
                'timestamp': datetime.fromtimestamp(block.timestamp).isoformat(),
                'transactions': block.transactions,
                'proof': block.proof,
                'is_valid': block.is_valid
            })
        return blocks


# ========== SINGLETON INSTANCE ==========
_blockchain_core_instance = None

def get_blockchain_core():
    """Get or create the blockchain core instance"""
    global _blockchain_core_instance
    if _blockchain_core_instance is None:
        _blockchain_core_instance = BlockchainCore()
    return _blockchain_core_instance