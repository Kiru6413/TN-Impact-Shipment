import json
from datetime import datetime
import os
from blockchain import blockchain

AUDIT_FILE = "backend/audit_log.json"

def log_action(shipment_id, action, user, user_email, data_snapshot):
    entry = {
        "shipment_id": shipment_id,
        "action": action,
        "approved_by": user,
        "user_email": user_email,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "data_snapshot": data_snapshot
    }

    # Add to blockchain
    blockchain.add_audit_entry(action, user, shipment_id, data_snapshot)

    # Ensure directory exists
    os.makedirs(os.path.dirname(AUDIT_FILE), exist_ok=True)

    try:
        with open(AUDIT_FILE, "r") as f:
            logs = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        logs = []

    logs.append(entry)

    with open(AUDIT_FILE, "w") as f:
        json.dump(logs, f, indent=2)

    return entry

def verify_audit_integrity():
    """Verify blockchain integrity"""
    is_valid, invalid_block = blockchain.verify_chain()
    return {
        "is_valid": is_valid,
        "invalid_block": invalid_block if not is_valid else None,
        "chain_length": len(blockchain.chain)
    }

def get_blockchain_status():
    """Get blockchain status"""
    return {
        "blocks": len(blockchain.chain),
        "transactions": sum(len(block['transactions']) for block in blockchain.chain),
        "genesis_timestamp": blockchain.chain[0]['timestamp'] if blockchain.chain else None
    }