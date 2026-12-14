# backend/notifications.py
from flask_socketio import SocketIO, emit
from flask_mail import Mail, Message
from flask import request
import json
import os
from datetime import datetime

# Initialize extensions
mail = Mail()

# Store active connections for user-specific notifications
connected_users = {}

# SocketIO will be initialized from app.py
socketio = None

# ==================== SOCKET.IO EVENTS ====================

def handle_connect():
    """Handle client connection"""
    print(f'🔌 Client connected: {request.sid}')

def handle_disconnect():
    """Handle client disconnection"""
    # Remove from connected users
    for email, sid in list(connected_users.items()):
        if sid == request.sid:
            del connected_users[email]
            print(f'🔌 Client disconnected: {email}')
            break

def handle_register(data):
    """Register user for notifications"""
    email = data.get('email')
    if email:
        connected_users[email] = request.sid
        print(f'📱 User registered for notifications: {email}')
        emit('registered', {'status': 'success', 'email': email})

def init_notifications(app, socketio_instance):
    """Initialize notifications with app instance and socketio"""
    global socketio
    socketio = socketio_instance
    mail.init_app(app)
    
    # Register event handlers
    socketio.on_event('connect', handle_connect)
    socketio.on_event('disconnect', handle_disconnect)
    socketio.on_event('register', handle_register)
    
    print("✅ Notifications initialized (SocketIO + Mail)")

# ==================== NOTIFICATION FUNCTIONS ====================

def notify_expert(shipment_id, shipment_data):
    """Notify all experts about pending approval"""
    print(f"🔔 Sending notification: New shipment {shipment_id} requires review")
    
    # Get all expert emails
    experts = get_expert_emails()
    
    # Send to connected experts via socket
    for expert_email in experts:
        if expert_email in connected_users:
            socketio.emit('new_pending_shipment', {
                'shipment_id': shipment_id,
                'message': 'New shipment requires review',
                'product': shipment_data.get('product_name', 'Unknown'),
                'confidence': shipment_data.get('hs_confidence', '0%'),
                'timestamp': datetime.now().isoformat()
            }, room=connected_users[expert_email])
            print(f"🔔 Real-time notification sent to expert: {expert_email}")
    
    # Also send email to experts
    send_expert_notification_email(shipment_id, shipment_data)

def notify_shipper(shipment_id, status, user_email, user_name):
    """Notify shipper about approval/rejection"""
    print(f"🔔 Sending notification: Shipment {shipment_id} {status} to {user_email}")
    
    # Send to connected shipper via socket
    if user_email in connected_users:
        try:
            socketio.emit('shipment_status_update', {
                'shipment_id': shipment_id,
                'status': status,
                'message': f'Your shipment has been {status}',
                'timestamp': datetime.now().isoformat()
            }, room=connected_users[user_email])
            print(f"🔔 Real-time notification sent to shipper: {user_email}")
        except Exception as e:
            print(f"⚠️ Socket notification failed: {e}")
    
    # Send email to shipper
    send_shipper_notification_email(shipment_id, status, user_email, user_name)

def notify_admin(message, data=None):
    """Notify all admins about important events"""
    admins = get_admin_emails()
    
    for admin_email in admins:
        if admin_email in connected_users:
            socketio.emit('admin_notification', {
                'message': message,
                'data': data,
                'timestamp': datetime.now().isoformat()
            }, room=connected_users[admin_email])

# ==================== EMAIL FUNCTIONS ====================

def send_expert_notification_email(shipment_id, shipment_data):
    """Send email notification to experts"""
    experts = get_expert_emails()
    
    if not experts:
        print("⚠️ No expert emails found")
        return
    
    try:
        from app import app
        
        with app.app_context():
            msg = Message(
                subject=f"🚀 New Shipment Requires Review: {shipment_id}",
                recipients=experts,
                sender=app.config.get('MAIL_DEFAULT_SENDER', 'noreply@customs-assistant.com')
            )
            
            msg.body = f"""
A new shipment has been uploaded and requires your review.

Shipment ID: {shipment_id}
Product: {shipment_data.get('product_name', 'Unknown')}
HS Code: {shipment_data.get('hs_code', 'Pending')}
Confidence: {shipment_data.get('hs_confidence', '0%')}
Value: ${shipment_data.get('total_value', '0')}
Origin: {shipment_data.get('country_of_origin', 'Unknown')}

Please login to review: http://localhost:5000/pages/dashboard.html

Thank you,
AI Customs Assistant
"""
            
            msg.html = f"""
<h2>🚀 New Shipment Requires Review</h2>
<p>A new shipment has been uploaded and requires your expert review.</p>

<table style="border-collapse: collapse; width: 100%; max-width: 600px; border: 1px solid #ddd;">
    <tr style="background: #f3f4f6;">
        <th style="padding: 10px; text-align: left; border: 1px solid #ddd;">Field</th>
        <th style="padding: 10px; text-align: left; border: 1px solid #ddd;">Value</th>
    </tr>
    <tr>
        <td style="padding: 10px; border: 1px solid #ddd;"><strong>Shipment ID</strong></td>
        <td style="padding: 10px; border: 1px solid #ddd;">{shipment_id}</td>
    </tr>
    <tr>
        <td style="padding: 10px; border: 1px solid #ddd;"><strong>Product</strong></td>
        <td style="padding: 10px; border: 1px solid #ddd;">{shipment_data.get('product_name', 'Unknown')}</td>
    </tr>
    <tr>
        <td style="padding: 10px; border: 1px solid #ddd;"><strong>HS Code</strong></td>
        <td style="padding: 10px; border: 1px solid #ddd;">{shipment_data.get('hs_code', 'Pending')}</td>
    </tr>
    <tr>
        <td style="padding: 10px; border: 1px solid #ddd;"><strong>Confidence</strong></td>
        <td style="padding: 10px; border: 1px solid #ddd;">{shipment_data.get('hs_confidence', '0%')}</td>
    </tr>
    <tr>
        <td style="padding: 10px; border: 1px solid #ddd;"><strong>Value</strong></td>
        <td style="padding: 10px; border: 1px solid #ddd;">${shipment_data.get('total_value', '0')}</td>
    </tr>
    <tr>
        <td style="padding: 10px; border: 1px solid #ddd;"><strong>Origin</strong></td>
        <td style="padding: 10px; border: 1px solid #ddd;">{shipment_data.get('country_of_origin', 'Unknown')}</td>
    </tr>
</table>

<p style="margin-top: 20px;">
    <a href="http://localhost:5000/pages/dashboard.html" 
       style="background: #3b82f6; color: white; padding: 12px 24px; 
              text-decoration: none; border-radius: 6px; display: inline-block;">
        🔍 Review Shipment
    </a>
</p>

<p style="color: #666; font-size: 12px; margin-top: 30px;">
    This is an automated message from AI Customs Assistant.<br>
    Please do not reply to this email.
</p>
"""
            
            mail.send(msg)
            print(f"📧 Expert notification email sent for {shipment_id} to {experts}")
            
    except Exception as e:
        print(f"⚠️ Failed to send expert email: {e}")
        import traceback
        traceback.print_exc()

def send_shipper_notification_email(shipment_id, status, user_email, user_name):
    """Send email notification to shipper"""
    try:
        from app import app
        
        with app.app_context():
            status_emoji = "✅" if status == "APPROVED" else "❌"
            status_color = "#10b981" if status == "APPROVED" else "#ef4444"
            
            msg = Message(
                subject=f"{status_emoji} Shipment {status}: {shipment_id}",
                recipients=[user_email],
                sender=app.config.get('MAIL_DEFAULT_SENDER', 'noreply@customs-assistant.com')
            )
            
            msg.body = f"""
Dear {user_name},

Your shipment {shipment_id} has been {status}.

Status: {status}

Login to view details: http://localhost:5000/pages/dashboard.html

Thank you for using AI Customs Assistant.
"""
            
            msg.html = f"""
<h2>{status_emoji} Shipment {status}</h2>
<p>Dear {user_name},</p>

<p>Your shipment <strong>{shipment_id}</strong> has been <span style="color: {status_color}; font-weight: bold;">{status}</span>.</p>

<div style="background: #f3f4f6; padding: 20px; border-radius: 8px; margin: 20px 0;">
    <p style="margin: 0;"><strong>Status:</strong> {status}</p>
</div>

<p style="margin-top: 20px;">
    <a href="http://localhost:5000/pages/dashboard.html" 
       style="background: #3b82f6; color: white; padding: 12px 24px; 
              text-decoration: none; border-radius: 6px; display: inline-block;">
        📋 View Shipment Details
    </a>
</p>

<p style="color: #666; font-size: 12px; margin-top: 30px;">
    Thank you for using AI Customs Assistant.
</p>
"""
            
            mail.send(msg)
            print(f"📧 Shipper notification email sent to {user_email}")
            
    except Exception as e:
        print(f"⚠️ Failed to send shipper email: {e}")
        import traceback
        traceback.print_exc()

# ==================== HELPER FUNCTIONS ====================

def get_expert_emails():
    """Get all expert emails from users.json"""
    try:
        with open('backend/users.json', 'r') as f:
            users = json.load(f)
        
        experts = [user['email'] for user in users if user.get('role') == 'EXPERT']
        print(f"📋 Found expert emails: {experts}")
        return experts
    except Exception as e:
        print(f"⚠️ Error getting expert emails: {e}")
        return []

def get_admin_emails():
    """Get all admin emails from users.json"""
    try:
        with open('backend/users.json', 'r') as f:
            users = json.load(f)
        
        admins = [user['email'] for user in users if user.get('role') == 'ADMIN']
        return admins
    except Exception as e:
        print(f"⚠️ Error getting admin emails: {e}")
        return []