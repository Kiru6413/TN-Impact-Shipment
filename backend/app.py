from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO  # ✅ ADD THIS IMPORT
import json
import os
from chatbot import chatbot
import traceback
from datetime import datetime

# Import image classifier
from image_classifier import ImageHSClassifier

# Import QR generator
from qr_generator import qr_generator

# Initialize app first
app = Flask(__name__)
CORS(app)

# ===== EMAIL CONFIGURATION =====
from email_config import ACTIVE_CONFIG
app.config.update(ACTIVE_CONFIG)

# ===== INITIALIZE SOCKETIO =====
socketio = SocketIO(app, cors_allowed_origins="*")  # ✅ MOVED HERE

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# User data files
USER_SHIPMENTS_FILE = "backend/user_shipments.json"
AUDIT_FILE = "backend/audit_log.json"

# Import other modules after app initialization
from tracking import create_tracking, update_tracking, get_tracking, get_user_tracking
from audit_logger import log_action
from document_generator import (
    generate_invoice,
    generate_packing_list,
    generate_customs_declaration
)
from compliance_checker import run_compliance_checks
from hs_classifier import suggest_hs_code, get_ml_status, retrain_ml_model
from auth import signup_user, login_user
from extractor import extract_invoice_data, generate_excel, generate_pdf
from shipping_api import ShippingAPI
from analytics import DutyPredictor
from analytics_dashboard import AnalyticsDashboard
from notifications import mail, init_notifications, notify_expert, notify_shipper  # ✅ REMOVED socketio from import

# Initialize services
duty_predictor = DutyPredictor()
shipping_api = ShippingAPI()
analytics = AnalyticsDashboard()

# Initialize image classifier
image_classifier = ImageHSClassifier()

# Initialize notifications (pass app and socketio)
init_notifications(app, socketio)  # ✅ PASS SOCKETIO

# Get base directory for frontend files
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ===== GLOBAL ERROR HANDLER =====
@app.errorhandler(Exception)
def handle_exception(e):
    """Global error handler for all unhandled exceptions"""
    print(f"🔥 Unhandled exception: {str(e)}")
    traceback.print_exc()
    
    response = {
        "error": "Internal server error",
        "message": str(e) if app.debug else "An unexpected error occurred. Please try again later."
    }
    return jsonify(response), 500

# ===== REQUEST LOGGING =====
@app.before_request
def log_request_info():
    """Log request details for debugging"""
    if app.debug:
        print(f"\n📥 {request.method} {request.path}")
        if request.method == 'POST' and request.is_json:
            print(f"   Body: {request.json}")

# ===== HELPER FUNCTIONS =====
def safe_json_load(filepath, default=None):
    """Safely load JSON file with error handling"""
    if default is None:
        default = {} if filepath.endswith('.json') else []
    
    try:
        if not os.path.exists(filepath):
            return default
        
        with open(filepath, 'r') as f:
            content = f.read().strip()
            if not content:
                return default
            return json.loads(content)
    except json.JSONDecodeError as e:
        print(f"⚠️ JSON decode error in {filepath}: {e}")
        return default
    except Exception as e:
        print(f"⚠️ Error reading {filepath}: {e}")
        return default

def safe_json_write(filepath, data):
    """Safely write JSON file"""
    try:
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        return True
    except Exception as e:
        print(f"⚠️ Error writing to {filepath}: {e}")
        return False

def get_user_shipments():
    """Get all user shipments with error handling"""
    return safe_json_load(USER_SHIPMENTS_FILE, {})

def save_user_shipments(data):
    """Save user shipments with error handling"""
    return safe_json_write(USER_SHIPMENTS_FILE, data)

def get_user_role(email):
    """Get role of a user by email"""
    try:
        users = safe_json_load("backend/users.json", [])
        
        for user in users:
            if user.get("email") == email:
                role = user.get("role", "SHIPPER").upper()
                if email == "kiruthiga6413@gmail.com":
                    return "ADMIN"
                elif email == "radha6413@gmail.com":
                    return "EXPERT"
                return role
    except Exception as e:
        print(f"⚠️ Error in get_user_role: {e}")
    
    return "SHIPPER"

def get_all_pending_shipments():
    """Get ALL pending shipments from all users"""
    shipments = get_user_shipments()
    all_pending = []
    
    audit_logs = safe_json_load(AUDIT_FILE, [])
    processed_ids = [log.get("shipment_id") for log in audit_logs if log.get("shipment_id")]
    
    for email, user_shipments in shipments.items():
        for shipment in user_shipments:
            shipment_id = shipment.get("shipment_id")
            if shipment_id not in processed_ids:
                if shipment.get("status") not in ["APPROVED", "REJECTED"]:
                    shipment_with_meta = shipment.copy()
                    shipment_with_meta["shipper_email"] = email
                    all_pending.append(shipment_with_meta)
    
    return all_pending

def get_user_pending_shipments(email):
    """Get pending shipments for a specific user"""
    shipments = get_user_shipments()
    user_shipments = shipments.get(email, [])
    
    audit_logs = safe_json_load(AUDIT_FILE, [])
    processed_ids = [
        log["shipment_id"] for log in audit_logs 
        if log.get("user_email") == email and log.get("shipment_id")
    ]
    
    pending = []
    for s in user_shipments:
        if s.get("shipment_id") not in processed_ids and s.get("status") not in ["APPROVED", "REJECTED"]:
            pending.append(s)
    
    return pending

def load_all_shipments():
    """Load all shipments with their status"""
    shipments = get_user_shipments()
    all_shipments = []
    
    audit_logs = safe_json_load(AUDIT_FILE, [])
    processed_map = {log["shipment_id"]: log for log in audit_logs if log.get("shipment_id")}
    
    for email, user_shipments in shipments.items():
        for shipment in user_shipments:
            try:
                shipment_copy = shipment.copy()
                shipment_copy["uploaded_by"] = email
                
                shipment_id = shipment.get("shipment_id")
                
                if shipment.get("status") in ["APPROVED", "REJECTED"]:
                    shipment_copy["status"] = shipment["status"]
                    if shipment_id in processed_map:
                        log = processed_map[shipment_id]
                        shipment_copy["approved_by"] = log.get("user", "Unknown")
                        shipment_copy["approved_at"] = log.get("timestamp", "Unknown")
                    else:
                        shipment_copy["approved_by"] = None
                        shipment_copy["approved_at"] = None
                elif shipment_id in processed_map:
                    log = processed_map[shipment_id]
                    shipment_copy["status"] = log["action"]
                    shipment_copy["approved_by"] = log.get("user", "Unknown")
                    shipment_copy["approved_at"] = log.get("timestamp", "Unknown")
                else:
                    shipment_copy["status"] = "PENDING"
                    shipment_copy["approved_by"] = None
                    shipment_copy["approved_at"] = None
                
                all_shipments.append(shipment_copy)
            except Exception as e:
                print(f"⚠️ Error processing shipment {shipment.get('shipment_id')}: {e}")
                continue
    
    return all_shipments

# ===== FRONTEND SERVING ROUTES =====
@app.route("/")
def serve_login():
    """Serve the login page"""
    try:
        return send_from_directory(os.path.join(BASE_DIR, "frontend/pages"), "login.html")
    except Exception as e:
        return f"Error loading login page: {str(e)}", 500

@app.route("/pages/<path:path>")
def serve_pages(path):
    """Serve HTML pages from frontend/pages directory"""
    try:
        return send_from_directory(os.path.join(BASE_DIR, "frontend/pages"), path)
    except Exception as e:
        return f"Error loading page: {str(e)}", 404

@app.route("/js/<path:path>")
def serve_js(path):
    """Serve JavaScript files from frontend/js directory"""
    try:
        return send_from_directory(os.path.join(BASE_DIR, "frontend/js"), path)
    except Exception as e:
        return f"Error loading JS: {str(e)}", 404

@app.route("/css/<path:path>")
def serve_css(path):
    """Serve CSS files from frontend/css directory"""
    try:
        return send_from_directory(os.path.join(BASE_DIR, "frontend/css"), path)
    except Exception as e:
        return f"Error loading CSS: {str(e)}", 404

# ===== API ROUTES =====
@app.route("/api/signup", methods=["POST"])
def signup():
    try:
        data = request.json
        if not data:
            return {"message": "No data provided"}, 400
        return signup_user(data)
    except Exception as e:
        print(f"❌ Signup error: {e}")
        traceback.print_exc()
        return {"message": f"Signup failed: {str(e)}"}, 500

@app.route("/api/login", methods=["POST"])
def login():
    try:
        data = request.json
        if not data:
            return {"message": "No data provided"}, 400
        return login_user(data)
    except Exception as e:
        print(f"❌ Login error: {e}")
        traceback.print_exc()
        return {"message": f"Login failed: {str(e)}"}, 500

@app.route("/api/dashboard-stats", methods=["POST"])
def dashboard_stats():
    try:
        data = request.json
        user_email = data.get("email") if data else None
        
        if not user_email:
            return {"message": "User email required"}, 400
        
        user_role = get_user_role(user_email)
        
        if user_role in ["ADMIN", "EXPERT"]:
            all_shipments = load_all_shipments()
            total_shipments = len(all_shipments)
            pending_count = len([s for s in all_shipments if s.get("status") == "PENDING"])
            approved = len([s for s in all_shipments if s.get("status") == "APPROVED"])
            
            compliance_warnings = 0
            for shipment in all_shipments:
                if "compliance_warnings" in shipment:
                    compliance_warnings += len(shipment["compliance_warnings"])
            
        else:
            shipments = get_user_shipments()
            user_shipments = shipments.get(user_email, [])
            
            pending_count = 0
            approved = 0
            
            for shipment in user_shipments:
                if shipment.get("status") == "APPROVED":
                    approved += 1
                elif shipment.get("status") != "APPROVED" and shipment.get("status") != "REJECTED":
                    pending_count += 1
            
            total_shipments = len(user_shipments)
            
            compliance_warnings = 0
            for shipment in user_shipments:
                if "compliance_warnings" in shipment:
                    compliance_warnings += len(shipment["compliance_warnings"])
        
        return {
            "total_shipments": total_shipments,
            "pending_review": pending_count,
            "compliance_warnings": compliance_warnings,
            "cleared_shipments": approved
        }
    except Exception as e:
        print("❌ Error in dashboard-stats:", str(e))
        traceback.print_exc()
        return {
            "total_shipments": 0,
            "pending_review": 0,
            "compliance_warnings": 0,
            "cleared_shipments": 0
        }

@app.route("/api/upload", methods=["POST"])
def upload_documents():
    print("\n🚀 STEP 1: Upload route hit")

    try:
        user_email = request.form.get("user_email")
        user_name = request.form.get("user_name")

        if not user_email:
            return {"message": "User email required"}, 400

        user_role = get_user_role(user_email)
        if user_role == "EXPERT":
            return {"message": "Experts cannot upload documents. Only SHIPPER and ADMIN can upload."}, 403

        invoice = request.files.get("invoice")
        packing = request.files.get("packing")

        if (not invoice or invoice.filename == "") and (not packing or packing.filename == ""):
            return {"message": "Please provide at least one file"}, 400

        extracted_data = {}
        excel_filename = None
        pdf_filename = None
        invoice_doc = None
        packing_doc = None
        customs_doc = None

        if invoice and invoice.filename != "":
            safe_email = user_email.replace('@', '_').replace('.', '_')
            invoice_filename = f"{safe_email}_{invoice.filename}"
            invoice_path = os.path.join(UPLOAD_FOLDER, invoice_filename)
            invoice.save(invoice_path)
            print(f"📄 STEP 2: Invoice saved to {invoice_path}")

            extracted_data = extract_invoice_data(invoice_path)
            print(f"📊 STEP 3: Extracted data: {extracted_data}")

            hs_result = suggest_hs_code(extracted_data.get("product_name", ""))
            extracted_data["hs_code"] = hs_result.get("hs_code")
            extracted_data["hs_confidence"] = hs_result.get("confidence")
            extracted_data["hs_explanation"] = hs_result.get("explanation")

            compliance = run_compliance_checks(extracted_data)
            extracted_data["compliance_status"] = compliance["compliance_status"]
            extracted_data["compliance_warnings"] = compliance["warnings"]

            human_review_required = False
            review_reason = []

            try:
                value = float(extracted_data.get("total_value", 0))
                if value > 10000:
                    human_review_required = True
                    review_reason.append("High-value shipment (> $10,000 USD)")
            except (ValueError, TypeError):
                pass

            if extracted_data.get("hs_code") in ["8517", "8471"]:
                human_review_required = True
                review_reason.append("Product requires special license")

            extracted_data["requires_expert_review"] = human_review_required
            extracted_data["review_reason"] = review_reason

            invoice_doc = generate_invoice(extracted_data, user_email)
            packing_doc = generate_packing_list(extracted_data, user_email)
            customs_doc = generate_customs_declaration(extracted_data, user_email)
            print(f"📝 STEP 7: Documents generated")

            excel_path = generate_excel(extracted_data, user_email)
            pdf_path = generate_pdf(extracted_data, user_email)

            excel_filename = os.path.basename(excel_path)
            pdf_filename = os.path.basename(pdf_path)
            print(f"📁 STEP 9: Output files: {excel_filename}, {pdf_filename}")

        if packing and packing.filename != "":
            safe_email = user_email.replace('@', '_').replace('.', '_')
            packing_filename = f"{safe_email}_{packing.filename}"
            packing_path = os.path.join(UPLOAD_FOLDER, packing_filename)
            packing.save(packing_path)
            print(f"📦 Packing list saved to {packing_path}")
            
            if not extracted_data:
                extracted_data = extract_invoice_data(packing_path)
                
                if extracted_data:
                    hs_result = suggest_hs_code(extracted_data.get("product_name", ""))
                    extracted_data["hs_code"] = hs_result.get("hs_code")
                    extracted_data["hs_confidence"] = hs_result.get("confidence")
                    extracted_data["hs_explanation"] = hs_result.get("explanation")
                    
                    compliance = run_compliance_checks(extracted_data)
                    extracted_data["compliance_status"] = compliance["compliance_status"]
                    extracted_data["compliance_warnings"] = compliance["warnings"]
                    
                    human_review_required = False
                    review_reason = []

                    try:
                        value = float(extracted_data.get("total_value", 0))
                        if value > 10000:
                            human_review_required = True
                            review_reason.append("High-value shipment (> $10,000 USD)")
                    except (ValueError, TypeError):
                        pass

                    if extracted_data.get("hs_code") in ["8517", "8471"]:
                        human_review_required = True
                        review_reason.append("Product requires special license")

                    extracted_data["requires_expert_review"] = human_review_required
                    extracted_data["review_reason"] = review_reason
                    
                    invoice_doc = generate_invoice(extracted_data, user_email)
                    packing_doc = generate_packing_list(extracted_data, user_email)
                    customs_doc = generate_customs_declaration(extracted_data, user_email)
                    
                    excel_path = generate_excel(extracted_data, user_email)
                    pdf_path = generate_pdf(extracted_data, user_email)
                    
                    excel_filename = os.path.basename(excel_path)
                    pdf_filename = os.path.basename(pdf_path)

        shipment_id = "SHIP-" + str(int(datetime.now().timestamp() * 1000))
        extracted_data["shipment_id"] = shipment_id
        extracted_data["upload_timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        extracted_data["status"] = "PENDING"
        extracted_data["user_email"] = user_email
        extracted_data["user_name"] = user_name

        shipments = get_user_shipments()
        if user_email not in shipments:
            shipments[user_email] = []
        shipments[user_email].append(extracted_data)
        save_user_shipments(shipments)

        create_tracking(shipment_id, user_email)

        # 🔔 SEND NOTIFICATION TO EXPERTS
        notify_expert(shipment_id, extracted_data)

        response = {
            "message": "Files processed successfully",
            "extracted_data": extracted_data,
            "documents": {
                "invoice": os.path.basename(invoice_doc) if invoice_doc else None,
                "packing_list": os.path.basename(packing_doc) if packing_doc else None,
                "customs_declaration": os.path.basename(customs_doc) if customs_doc else None
            },
            "excel": excel_filename,
            "pdf": pdf_filename
        }

        # Generate QR code for the new shipment
        try:
            qr_result = qr_generator.generate_qr_for_shipment(shipment_id, extracted_data)
            if qr_result['success']:
                # Add QR info to response
                response['qr_code'] = qr_result['qr_base64']
                print(f"✅ QR Code generated for {shipment_id}")
        except Exception as e:
            print(f"⚠️ QR generation skipped: {e}")
        
        print("✅ Upload successful!")
        return response, 200

    except Exception as e:
        print("❌ ERROR in upload:", str(e))
        traceback.print_exc()
        return {
            "message": "Upload failed",
            "error": str(e) if app.debug else "An error occurred during processing"
        }, 500

@app.route("/api/outputs/<filename>")
def download_file(filename):
    """Download generated files"""
    try:
        return send_from_directory(
            directory=os.path.abspath("outputs"),
            path=filename,
            as_attachment=True
        )
    except Exception as e:
        return {"message": f"File not found: {str(e)}"}, 404

@app.route("/api/approve", methods=["POST"])
def approve_shipment():
    try:
        data = request.json
        if not data:
            return {"message": "No data provided"}, 400

        shipment_id = data.get("shipment_id")
        action = data.get("action")
        user_email = data.get("user_email")
        user_name = data.get("user_name")
        snapshot = data.get("shipment_data")

        if not all([shipment_id, action, user_email]):
            return {"message": "Missing required approval data"}, 400

        user_role = get_user_role(user_email)
        if user_role not in ["ADMIN", "EXPERT"]:
            return {"message": "You don't have permission to approve shipments"}, 403

        audit_entry = log_action(
            shipment_id=shipment_id,
            action=action,
            user=user_name,
            user_email=user_email,
            data_snapshot=snapshot
        )

        update_tracking(
            shipment_id, 
            "cleared" if action == "APPROVED" else "rejected",
            "Compliance Review",
            f"Shipment {action.lower()} by {user_name}"
        )

        # 🔔 NOTIFY SHIPPER
        shipper_email = None
        shipments = get_user_shipments()
        for email in shipments:
            for shipment in shipments[email]:
                if shipment.get("shipment_id") == shipment_id:
                    shipper_email = email
                    shipper_name = shipment.get("user_name", "User")
                    break
            if shipper_email:
                break
        
        if shipper_email:
            notify_shipper(shipment_id, action, shipper_email, shipper_name)

        if action == "APPROVED":
            try:
                all_shipments_data = get_user_shipments()
                shipment_to_submit = None
                
                for email in all_shipments_data:
                    for shipment in all_shipments_data[email]:
                        if shipment.get("shipment_id") == shipment_id:
                            shipment_to_submit = shipment
                            break
                    if shipment_to_submit:
                        break
                
                if shipment_to_submit:
                    submission_result = shipping_api.submit_to_customs_portal(shipment_to_submit)
                    print("📤 Submission Result:", submission_result)
                    
                    update_tracking(
                        shipment_id,
                        "submitted",
                        "Customs Portal",
                        f"Submitted to customs portal. ACK ID: {submission_result.get('portal_acknowledgment_id', 'Unknown')}"
                    )
            except Exception as e:
                print(f"⚠️ Error submitting to customs portal: {e}")

        shipments = get_user_shipments()
        updated = False
        
        for email in shipments:
            for i, shipment in enumerate(shipments[email]):
                if shipment.get("shipment_id") == shipment_id:
                    shipments[email][i]["status"] = action
                    print(f"✅ Updated shipment {shipment_id} status to {action}")
                    updated = True
                    break
            if updated:
                break
        
        if updated:
            save_user_shipments(shipments)

        return {
            "message": f"Shipment {action} successfully",
            "audit": audit_entry
        }, 200

    except Exception as e:
        print(f"❌ Error in approve_shipment: {e}")
        traceback.print_exc()
        return {"message": f"Approval failed: {str(e)}"}, 500

@app.route("/api/pending-shipments", methods=["POST"])
def get_pending_shipments():
    try:
        data = request.json
        user_email = data.get("email") if data else None
        
        if not user_email:
            return {"message": "User email required"}, 400
        
        user_role = get_user_role(user_email)
        
        if user_role in ["ADMIN", "EXPERT"]:
            pending = get_all_pending_shipments()
        else:
            pending = get_user_pending_shipments(user_email)
        
        return {"pending_shipments": pending}, 200
        
    except Exception as e:
        print(f"❌ Error in pending-shipments: {e}")
        return {"pending_shipments": []}, 200

@app.route("/api/shipments", methods=["GET"])
def get_shipments():
    try:
        role = request.args.get("role")
        email = request.args.get("email")
        
        if not role or not email:
            return {"message": "Role and email are required"}, 400
        
        shipments = load_all_shipments()
        
        if role == "ADMIN":
            return jsonify(shipments)
        
        if role == "EXPERT":
            pending_shipments = [s for s in shipments if s.get("status") == "PENDING"]
            return jsonify(pending_shipments)
        
        user_shipments = [s for s in shipments if s.get("uploaded_by") == email]
        return jsonify(user_shipments)
        
    except Exception as e:
        print(f"❌ Error in shipments: {e}")
        return {"message": str(e)}, 500

@app.route("/api/feedback", methods=["POST"])
def record_feedback():
    try:
        data = request.json
        if not data:
            return {"message": "No data provided"}, 400
            
        product_name = data.get("product_name")
        suggested_hs = data.get("suggested_hs")
        actual_hs = data.get("actual_hs")
        approved = data.get("approved", True)
        
        from hs_classifier import record_user_feedback
        result = record_user_feedback(product_name, suggested_hs, actual_hs, approved)
        
        return result, 200
        
    except Exception as e:
        print(f"❌ Error recording feedback: {e}")
        return {"message": f"Feedback recording failed: {str(e)}"}, 500

@app.route("/api/tracking/<shipment_id>", methods=["GET"])
def get_shipment_tracking(shipment_id):
    try:
        from tracking import get_tracking
        tracking = get_tracking(shipment_id)
        
        if tracking:
            return tracking, 200
        return {"message": "Tracking not found"}, 404
        
    except Exception as e:
        print(f"❌ Error in tracking: {e}")
        return {"message": str(e)}, 500

@app.route("/api/user-tracking", methods=["POST"])
def get_user_tracking_endpoint():
    try:
        data = request.json
        user_email = data.get("email") if data else None
        
        if not user_email:
            return {"message": "Email required"}, 400
        
        user_role = get_user_role(user_email)
        
        from tracking import get_user_tracking
        
        if user_role == "ADMIN":
            all_tracking = []
            shipments = get_user_shipments()
            for email in shipments:
                tracking = get_user_tracking(email)
                all_tracking.extend(tracking)
            return {"tracking": all_tracking}, 200
            
        elif user_role == "EXPERT":
            all_tracking = []
            shipments = get_all_pending_shipments()
            for shipment in shipments:
                tracking = get_tracking(shipment.get("shipment_id"))
                if tracking:
                    all_tracking.append(tracking)
            return {"tracking": all_tracking}, 200
            
        else:
            tracking = get_user_tracking(user_email)
            return {"tracking": tracking}, 200
            
    except Exception as e:
        print(f"❌ Error in user-tracking: {e}")
        return {"tracking": []}, 200

@app.route("/api/shipment-history", methods=["POST"])
def get_shipment_history():
    try:
        data = request.json
        user_email = data.get("email") if data else None
        
        if not user_email:
            return {"message": "User email required"}, 400
        
        user_role = get_user_role(user_email)
        
        audit_logs = safe_json_load(AUDIT_FILE, [])
        
        if user_role == "ADMIN":
            user_logs = audit_logs
        elif user_role == "EXPERT":
            user_logs = audit_logs
        else:
            user_logs = [log for log in audit_logs if log.get("user_email") == user_email]
        
        return {"history": user_logs[-50:]}, 200
        
    except Exception as e:
        print(f"❌ Error in shipment-history: {e}")
        return {"history": []}, 200

@app.route("/api/audit-logs", methods=["POST"])
def get_audit_logs():
    try:
        data = request.json
        user_email = data.get("email") if data else None
        
        if not user_email:
            return {"message": "User email required"}, 400
        
        user_role = get_user_role(user_email)
        
        if user_role != "ADMIN":
            return {"message": "Access denied"}, 403
        
        audit_logs = safe_json_load(AUDIT_FILE, [])
        return {"audit_logs": audit_logs}, 200
        
    except Exception as e:
        print(f"❌ Error in audit-logs: {e}")
        return {"audit_logs": []}, 200

@app.route("/api/my-shipments", methods=["POST"])
def get_my_shipments():
    try:
        data = request.json
        user_email = data.get("email") if data else None
        
        if not user_email:
            return {"message": "Email required"}, 400
        
        shipments = get_user_shipments()
        user_shipments = shipments.get(user_email, [])
        
        audit_logs = safe_json_load(AUDIT_FILE, [])
        processed_map = {log["shipment_id"]: log for log in audit_logs if log.get("shipment_id")}
        
        for shipment in user_shipments:
            shipment_id = shipment.get("shipment_id")
            if shipment.get("status") in ["APPROVED", "REJECTED"]:
                if shipment_id in processed_map:
                    log = processed_map[shipment_id]
                    shipment["approved_by"] = log.get("user", "Unknown")
                    shipment["approved_at"] = log.get("timestamp", "Unknown")
                else:
                    shipment["approved_by"] = None
                    shipment["approved_at"] = None
            elif shipment_id in processed_map:
                log = processed_map[shipment_id]
                shipment["status"] = log["action"]
                shipment["approved_by"] = log.get("user", "Unknown")
                shipment["approved_at"] = log.get("timestamp", "Unknown")
            else:
                shipment["status"] = "PENDING"
                shipment["approved_by"] = None
        
        return {"shipments": user_shipments}, 200
        
    except Exception as e:
        print(f"❌ Error in my-shipments: {e}")
        return {"shipments": []}, 200

# ===== ANALYTICS ENDPOINTS =====
@app.route("/api/analytics/clearance-trends", methods=["GET"])
def get_clearance_trends():
    """Get clearance time trends"""
    try:
        months = request.args.get('months', 6, type=int)
        return jsonify(analytics.get_clearance_trends(months))
    except Exception as e:
        print(f"❌ Error in clearance-trends: {e}")
        return {"error": str(e)}, 500

@app.route("/api/analytics/top-hs-codes", methods=["GET"])
def get_top_hs_codes():
    """Get top HS codes"""
    try:
        limit = request.args.get('limit', 10, type=int)
        return jsonify(analytics.get_top_hs_codes(limit))
    except Exception as e:
        print(f"❌ Error in top-hs-codes: {e}")
        return {"error": str(e)}, 500

@app.route("/api/analytics/compliance-distribution", methods=["GET"])
def get_compliance_distribution():
    """Get compliance status distribution"""
    try:
        return jsonify(analytics.get_compliance_distribution())
    except Exception as e:
        print(f"❌ Error in compliance-distribution: {e}")
        return {"error": str(e)}, 500

@app.route("/api/analytics/country-clearance", methods=["GET"])
def get_country_clearance():
    """Get clearance time by country"""
    try:
        return jsonify(analytics.get_clearance_by_country())
    except Exception as e:
        print(f"❌ Error in country-clearance: {e}")
        return {"error": str(e)}, 500

@app.route("/api/analytics/monthly-volume", methods=["GET"])
def get_monthly_volume():
    """Get monthly shipment volume"""
    try:
        months = request.args.get('months', 6, type=int)
        return jsonify(analytics.get_monthly_volume(months))
    except Exception as e:
        print(f"❌ Error in monthly-volume: {e}")
        return {"error": str(e)}, 500

@app.route("/api/analytics/summary", methods=["GET"])
def get_analytics_summary():
    """Get complete analytics summary"""
    try:
        return jsonify(analytics.get_dashboard_summary())
    except Exception as e:
        print(f"❌ Error in analytics-summary: {e}")
        return {"error": str(e)}, 500

# ===== IMAGE CLASSIFICATION ENDPOINT =====
@app.route("/api/classify-image", methods=["POST"])
def classify_image():
    """
    Endpoint for image-based HS code classification
    """
    try:
        # Get image from request
        if 'image' not in request.files:
            return {"error": "No image provided"}, 400
        
        image_file = request.files['image']
        filename = image_file.filename
        
        # Read image bytes
        image_bytes = image_file.read()
        
        # Get classification
        result = image_classifier.predict_from_image(image_bytes, filename)
        
        # Add confidence score formatting
        result['confidence_display'] = f"{result['confidence']}%"
        
        # Color based on confidence
        if result['confidence'] >= 80:
            result['color'] = '#10b981'  # Green
            result['level'] = 'HIGH'
        elif result['confidence'] >= 50:
            result['color'] = '#f59e0b'  # Orange
            result['level'] = 'MEDIUM'
        else:
            result['color'] = '#ef4444'  # Red
            result['level'] = 'LOW'
        
        return jsonify(result), 200
        
    except Exception as e:
        print(f"❌ Image classification error: {e}")
        traceback.print_exc()
        return {"error": str(e)}, 500

# ===== QR CODE ENDPOINTS =====

@app.route("/api/shipment/<shipment_id>/qr", methods=["GET"])
def generate_shipment_qr(shipment_id):
    """Generate QR code for a specific shipment"""
    try:
        result = qr_generator.generate_qr_from_shipment_id(shipment_id)
        
        if result['success']:
            return jsonify({
                'success': True,
                'qr_code': result['qr_base64'],
                'shipment_id': shipment_id,
                'download_url': qr_generator.get_qr_download_link(result['filename'])
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', 'Failed to generate QR code')
            }), 404
            
    except Exception as e:
        print(f"❌ QR Generation Error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route("/api/qr/download/<filename>")
def download_qr(filename):
    """Download QR code image"""
    try:
        return send_from_directory(
            directory=os.path.abspath("qr_codes"),
            path=filename,
            as_attachment=True
        )
    except Exception as e:
        return {"message": f"File not found: {str(e)}"}, 404


@app.route("/api/tracking/<shipment_id>/qr", methods=["GET"])
def get_tracking_qr(shipment_id):
    """Get QR code for tracking page"""
    try:
        result = qr_generator.generate_qr_from_shipment_id(shipment_id)
        
        if result['success']:
            return jsonify({
                'success': True,
                'qr_code': result['qr_base64'],
                'shipment_id': shipment_id
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Shipment not found'
            }), 404
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ===== ML STATUS ENDPOINTS =====
@app.route("/api/ml-status", methods=["GET"])
def ml_status():
    try:
        from hs_classifier import get_ml_status
        return get_ml_status(), 200
    except Exception as e:
        print(f"❌ Error in ml-status: {e}")
        return {"available": False, "trained": False, "message": str(e)}, 500

@app.route("/api/retrain-ml", methods=["POST"])
def retrain_ml():
    try:
        from hs_classifier import retrain_ml_model
        result = retrain_ml_model()
        return result, 200 if result.get("status") == "success" else 400
    except Exception as e:
        print(f"❌ Error in retrain-ml: {e}")
        return {"status": "error", "message": str(e)}, 500

# ===== HEALTH CHECK =====
@app.route("/api/health", methods=["GET"])
def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "ml_available": "scikit-learn available" if 'sklearn' in globals() else "scikit-learn not available",
        "image_classifier": "enabled",
        "qr_generator": "enabled",
        "notifications": "enabled",
        "analytics": "enabled"
    }, 200

# ===== CHATBOT API ENDPOINTS =====

@app.route("/api/chat", methods=["POST"])
def chat():
    """Chatbot endpoint for user queries"""
    try:
        data = request.json
        if not data:
            return {"message": "No data provided"}, 400
        
        question = data.get("question", "").strip()
        user_email = data.get("email")
        
        if not question:
            return {
                "answer": "Please ask a question!",
                "suggestions": ["What is HS code?", "How to track?", "What documents needed?"]
            }, 200
        
        # Get answer from chatbot
        response = chatbot.answer_query(question, user_email)
        
        return response, 200
        
    except Exception as e:
        print(f"❌ Chatbot error: {e}")
        traceback.print_exc()
        return {
            "answer": "Sorry, I'm having trouble right now. Please try again later.",
            "error": str(e)
        }, 500

@app.route("/api/chat/history", methods=["POST"])
def chat_history():
    """Get conversation history for a user"""
    try:
        data = request.json
        user_email = data.get("email") if data else None
        
        if not user_email:
            return {"message": "Email required"}, 400
        
        history = chatbot.get_conversation_history(user_email)
        return {"history": history}, 200
        
    except Exception as e:
        print(f"❌ Chat history error: {e}")
        return {"history": []}, 200

@app.route("/api/chat/clear", methods=["POST"])
def clear_chat():
    """Clear conversation history"""
    try:
        data = request.json
        user_email = data.get("email") if data else None
        
        if not user_email:
            return {"message": "Email required"}, 400
        
        result = chatbot.clear_history(user_email)
        return {"success": result, "message": "History cleared"}, 200
        
    except Exception as e:
        print(f"❌ Clear chat error: {e}")
        return {"success": False, "message": str(e)}, 500

if __name__ == "__main__":
    print("\n" + "="*60)
    print("🚀 AI Customs Assistant Server Starting...")
    print("="*60)
    print(f"📁 Upload folder: {UPLOAD_FOLDER}")
    print(f"📁 Outputs folder: outputs")
    print(f"📁 QR Codes folder: qr_codes")
    print(f"🔗 Server URL: http://127.0.0.1:5000")
    print(f"🔔 Notifications: SocketIO + Email enabled")
    print(f"📊 Analytics Dashboard: Enabled")
    print(f"📸 Image Classifier: Enabled")
    print(f"📱 QR Code Generator: Enabled")
    print("="*60 + "\n")
    
    # Run with socketio
    socketio.run(app, debug=True, host='127.0.0.1', port=5000)