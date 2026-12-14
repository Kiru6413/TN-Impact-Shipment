import json
import os
from datetime import datetime

# compute path relative to this file so it works regardless of cwd
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_FILE = os.path.join(BASE_DIR, "users.json")

# Fixed emails that cannot be changed
FIXED_ADMIN_EMAIL = "kiruthiga6413@gmail.com"
FIXED_EXPERT_EMAIL = "radha6413@gmail.com"

def load_users():
    if not os.path.exists(USERS_FILE):
        # return empty user list if file doesn't exist yet
        return []
    with open(USERS_FILE, "r") as f:
        return json.load(f)

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=4)

def signup_user(data):
    users = load_users()

    email = data.get("email")
    name = data.get("name")
    password = data.get("password")
    requested_role = data.get("role", "SHIPPER")
    
    # Check if user already exists
    for user in users:
        if user["email"] == email:
            return {"message": "User already exists"}, 400
    
    # SECURITY: Prevent creating new ADMIN or EXPERT accounts
    if requested_role in ["ADMIN", "EXPERT"]:
        # Check if these emails are being used for admin/expert
        if requested_role == "ADMIN" and email != FIXED_ADMIN_EMAIL:
            return {"message": "Cannot create Admin account. Only one fixed Admin allowed."}, 403
        if requested_role == "EXPERT" and email != FIXED_EXPERT_EMAIL:
            return {"message": "Cannot create Expert account. Only one fixed Expert allowed."}, 403
        
        # Check if admin/expert already exists
        for user in users:
            if user["role"] == requested_role:
                return {"message": f"{requested_role} account already exists"}, 400
    
    # Determine final role based on fixed emails
    if email == FIXED_ADMIN_EMAIL:
        final_role = "ADMIN"
    elif email == FIXED_EXPERT_EMAIL:
        final_role = "EXPERT"
    else:
        final_role = "SHIPPER"

    new_user = {
        "name": name,
        "email": email,
        "password": password,
        "role": final_role,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "locked": True if final_role in ["ADMIN", "EXPERT"] else False
    }

    users.append(new_user)
    save_users(users)

    return {"message": "Signup successful", "assigned_role": final_role}, 200

def login_user(data):
    """Login function - called from app.py"""
    users = load_users()

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return {"message": "Email and password required"}, 400

    for user in users:
        if user["email"] == email and user["password"] == password:
            # Force correct roles for fixed accounts on login
            final_role = user["role"]
            if email == FIXED_ADMIN_EMAIL:
                final_role = "ADMIN"
            elif email == FIXED_EXPERT_EMAIL:
                final_role = "EXPERT"
            
            return {
                "message": "Login successful",
                "name": user["name"],
                "email": user["email"],
                "role": final_role
            }, 200

    return {"message": "Invalid credentials"}, 401

def get_user_by_email(email):
    """Get user details by email"""
    users = load_users()
    for user in users:
        if user["email"] == email:
            return user
    return None

def update_user_role(email, new_role):
    """Update user role (Admin only function)"""
    users = load_users()
    for user in users:
        if user["email"] == email:
            user["role"] = new_role
            save_users(users)
            return {"message": f"User {email} role updated to {new_role}"}, 200
    return {"message": "User not found"}, 404

def get_all_users():
    """Get all users (Admin only)"""
    return load_users()