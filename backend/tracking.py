import json
from datetime import datetime, timedelta
import random
import os

TRACKING_FILE = "backend/tracking.json"

def ensure_tracking_file():
    """Ensure tracking file exists with proper structure"""
    os.makedirs(os.path.dirname(TRACKING_FILE), exist_ok=True)
    if not os.path.exists(TRACKING_FILE):
        with open(TRACKING_FILE, 'w') as f:
            json.dump({}, f)

def load_tracking_data():
    ensure_tracking_file()
    try:
        with open(TRACKING_FILE, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_tracking_data(data):
    ensure_tracking_file()
    with open(TRACKING_FILE, 'w') as f:
        json.dump(data, f, indent=2)

def create_tracking(shipment_id, user_email):
    """Create tracking record for new shipment"""
    tracking_data = load_tracking_data()
    
    tracking_data[shipment_id] = {
        "shipment_id": shipment_id,
        "user_email": user_email,
        "status": "submitted",
        "location": "Document Processing",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "events": [{
            "status": "submitted",
            "location": "System",
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "description": "Documents submitted for processing"
        }],
        "estimated_delivery": (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
    }
    
    save_tracking_data(tracking_data)
    return tracking_data[shipment_id]

def update_tracking(shipment_id, new_status, location, description=""):
    """Update tracking status"""
    tracking_data = load_tracking_data()
    
    if shipment_id in tracking_data:
        tracking_data[shipment_id]["status"] = new_status
        tracking_data[shipment_id]["location"] = location
        tracking_data[shipment_id]["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        tracking_data[shipment_id]["events"].append({
            "status": new_status,
            "location": location,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "description": description
        })
        
        save_tracking_data(tracking_data)
        return True
    return False

def get_tracking(shipment_id):
    """Get tracking info for shipment"""
    tracking_data = load_tracking_data()
    return tracking_data.get(shipment_id)

def get_user_tracking(user_email):
    """Get all tracking for a user"""
    tracking_data = load_tracking_data()
    user_tracking = []
    
    for shipment_id, data in tracking_data.items():
        if data.get("user_email") == user_email:
            user_tracking.append(data)
    
    # Sort by timestamp (newest first)
    user_tracking.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return user_tracking