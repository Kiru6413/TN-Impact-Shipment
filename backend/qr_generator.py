# backend/qr_generator.py
import qrcode
import base64
import json
from io import BytesIO
import os
from datetime import datetime

class QRGenerator:
    def __init__(self):
        self.qr_folder = "qr_codes"
        # Create QR codes folder if not exists
        os.makedirs(self.qr_folder, exist_ok=True)
    
    def generate_qr_for_shipment(self, shipment_id, shipment_data):
        """
        Generate QR code with all shipment info
        Returns: base64 image string and file path
        """
        try:
            # Encode shipment data
            qr_data = {
                'shipment_id': shipment_id,
                'hs_code': shipment_data.get('hs_code', 'N/A'),
                'product': shipment_data.get('product_name', 'Unknown'),
                'status': shipment_data.get('status', 'PENDING'),
                'value': shipment_data.get('total_value', '0'),
                'origin': shipment_data.get('country_of_origin', 'Unknown'),
                'tracking_url': f"http://localhost:5000/api/tracking/{shipment_id}",
                'generated': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            # Convert to JSON string
            data_str = json.dumps(qr_data, indent=2)
            
            # Generate QR code
            qr = qrcode.QRCode(
                version=1,
                box_size=10,
                border=4,
                error_correction=qrcode.constants.ERROR_CORRECT_H  # High error correction
            )
            qr.add_data(data_str)
            qr.make(fit=True)
            
            # Create image
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Save to file
            filename = f"qr_{shipment_id}.png"
            filepath = os.path.join(self.qr_folder, filename)
            img.save(filepath)
            
            # Convert to base64 for web display
            buffered = BytesIO()
            img.save(buffered, format="PNG")
            img_str = base64.b64encode(buffered.getvalue()).decode()
            
            return {
                'success': True,
                'qr_base64': f"data:image/png;base64,{img_str}",
                'qr_file': filepath,
                'filename': filename,
                'data': qr_data
            }
            
        except Exception as e:
            print(f"❌ QR Generation Error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def generate_qr_from_shipment_id(self, shipment_id):
        """
        Generate QR code using existing shipment data from database
        """
        try:
            # Load shipment data from your existing system
            from app import get_user_shipments  # Import your existing function
            
            shipments = get_user_shipments()
            
            # Find the shipment
            for email, user_shipments in shipments.items():
                for shipment in user_shipments:
                    if shipment.get('shipment_id') == shipment_id:
                        return self.generate_qr_for_shipment(shipment_id, shipment)
            
            return {
                'success': False,
                'error': 'Shipment not found'
            }
            
        except Exception as e:
            print(f"❌ Error: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_qr_download_link(self, filename):
        """Get download link for QR code"""
        return f"/api/qr/download/{filename}"


# Create global instance
qr_generator = QRGenerator()