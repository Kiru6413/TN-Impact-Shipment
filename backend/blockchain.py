import json
import hashlib
from datetime import datetime
import os

# Simple blockchain implementation (no actual crypto needed for demo)
class SimpleBlockchain:
    def __init__(self):
        self.chain = []
        self.pending_transactions = []
        self.load_chain()
        
    def load_chain(self):
        """Load existing chain from file"""
        try:
            with open('backend/blockchain_data.json', 'r') as f:
                data = json.load(f)
                self.chain = data.get('chain', [])
        except FileNotFoundError:
            # Create genesis block
            self.create_genesis_block()
    
    def save_chain(self):
        """Save chain to file"""
        with open('backend/blockchain_data.json', 'w') as f:
            json.dump({'chain': self.chain}, f, indent=2)
    
    def create_genesis_block(self):
        """Create the first block"""
        genesis_block = {
            'index': 0,
            'timestamp': str(datetime.now()),
            'transactions': [],
            'previous_hash': '0' * 64,
            'hash': self.calculate_hash(0, [], '0' * 64, str(datetime.now()))
        }
        self.chain.append(genesis_block)
        self.save_chain()
    
    def calculate_hash(self, index, transactions, previous_hash, timestamp):
        """Calculate SHA-256 hash of block"""
        block_string = json.dumps({
            'index': index,
            'timestamp': timestamp,
            'transactions': transactions,
            'previous_hash': previous_hash
        }, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()
    
    def add_block(self, transactions):
        """Add new block to chain"""
        previous_block = self.chain[-1]
        new_block = {
            'index': len(self.chain),
            'timestamp': str(datetime.now()),
            'transactions': transactions,
            'previous_hash': previous_block['hash'],
            'hash': self.calculate_hash(
                len(self.chain),
                transactions,
                previous_block['hash'],
                str(datetime.now())
            )
        }
        self.chain.append(new_block)
        self.save_chain()
        return new_block
    
    def add_audit_entry(self, action, user, shipment_id, data):
        """Add audit entry as transaction"""
        transaction = {
            'action': action,
            'user': user,
            'shipment_id': shipment_id,
            'timestamp': str(datetime.now()),
            'data_hash': hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest(),
            'data_summary': {
                'hs_code': data.get('hs_code'),
                'product': data.get('product_name'),
                'value': data.get('total_value')
            }
        }
        
        self.pending_transactions.append(transaction)
        
        # Create new block every 5 transactions or immediately for approvals
        if len(self.pending_transactions) >= 5 or action in ['APPROVED', 'REJECTED']:
            return self.add_block(self.pending_transactions)
        
        return transaction
    
    def verify_chain(self):
        """Verify blockchain integrity"""
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i-1]
            
            # Check hash
            calculated_hash = self.calculate_hash(
                current['index'],
                current['transactions'],
                current['previous_hash'],
                current['timestamp']
            )
            
            if current['hash'] != calculated_hash:
                return False, i
            
            # Check previous hash link
            if current['previous_hash'] != previous['hash']:
                return False, i
        
        return True, -1
    
    def get_shipment_history(self, shipment_id):
        """Get all transactions for a shipment"""
        history = []
        for block in self.chain:
            for transaction in block['transactions']:
                if transaction.get('shipment_id') == shipment_id:
                    history.append({
                        'block_index': block['index'],
                        'block_hash': block['hash'],
                        'timestamp': block['timestamp'],
                        'transaction': transaction
                    })
        return history

# Initialize blockchain
blockchain = SimpleBlockchain()