import requests
import json
import time
import random
from datetime import datetime, timedelta


class ShippingAPI:
    def __init__(self):
        # In production, use environment variables
        self.fedex_api_key = "YOUR_FEDEX_API_KEY"
        self.dhl_api_key = "YOUR_DHL_API_KEY"
        self.ups_api_key = "YOUR_UPS_API_KEY"

    # -----------------------------------------
    # Calculate Shipping Cost
    # -----------------------------------------
    def calculate_shipping_cost(self, carrier, origin, destination, weight, dimensions):
        if carrier == "fedex":
            return self.calculate_fedex_cost(origin, destination, weight, dimensions)
        elif carrier == "dhl":
            return self.calculate_dhl_cost(origin, destination, weight, dimensions)
        elif carrier == "ups":
            return self.calculate_ups_cost(origin, destination, weight, dimensions)
        else:
            return self.calculate_estimated_cost(origin, destination, weight)

    # -----------------------------------------
    # FedEx Cost
    # -----------------------------------------
    def calculate_fedex_cost(self, origin, destination, weight, dimensions):
        base_rate = 25
        weight_charge = weight * 2.5
        distance_factor = 1.2

        total = (base_rate + weight_charge) * distance_factor

        return {
            "carrier": "FedEx",
            "service": "International Economy",
            "total": round(total, 2),
            "currency": "USD",
            "transit_days": 5,
            "estimated_delivery": (
                datetime.now() + timedelta(days=5)
            ).strftime("%Y-%m-%d")
        }

    # -----------------------------------------
    # DHL Cost
    # -----------------------------------------
    def calculate_dhl_cost(self, origin, destination, weight, dimensions):
        base_rate = 28
        weight_charge = weight * 2.3

        total = base_rate + weight_charge

        return {
            "carrier": "DHL",
            "service": "Express Worldwide",
            "total": round(total, 2),
            "currency": "USD",
            "transit_days": 3,
            "estimated_delivery": (
                datetime.now() + timedelta(days=3)
            ).strftime("%Y-%m-%d")
        }

    # -----------------------------------------
    # UPS Cost
    # -----------------------------------------
    def calculate_ups_cost(self, origin, destination, weight, dimensions):
        base_rate = 22
        weight_charge = weight * 2.7

        total = base_rate + weight_charge

        return {
            "carrier": "UPS",
            "service": "Worldwide Expedited",
            "total": round(total, 2),
            "currency": "USD",
            "transit_days": 4,
            "estimated_delivery": (
                datetime.now() + timedelta(days=4)
            ).strftime("%Y-%m-%d")
        }

    # -----------------------------------------
    # Generic Estimation
    # -----------------------------------------
    def calculate_estimated_cost(self, origin, destination, weight):
        base_rate = 30
        weight_charge = weight * 2.0

        return {
            "carrier": "Estimated",
            "service": "Standard Shipping",
            "total": round(base_rate + weight_charge, 2),
            "currency": "USD",
            "transit_days": 7,
            "estimated_delivery": (
                datetime.now() + timedelta(days=7)
            ).strftime("%Y-%m-%d")
        }

    # -----------------------------------------
    # Create Shipment
    # -----------------------------------------
    def create_shipment(self, carrier, shipment_data):
        tracking_number = f"{carrier.upper()}{datetime.now().strftime('%Y%m%d%H%M%S')}"

        return {
            "success": True,
            "tracking_number": tracking_number,
            "carrier": carrier,
            "label_url": f"https://example.com/label/{tracking_number}",
            "estimated_delivery": (
                datetime.now() + timedelta(days=5)
            ).strftime("%Y-%m-%d")
        }

    # -----------------------------------------
    # Track Shipment
    # -----------------------------------------
    def track_shipment(self, carrier, tracking_number):
        return {
            "tracking_number": tracking_number,
            "carrier": carrier,
            "status": "In Transit",
            "location": "Customs Clearance",
            "estimated_delivery": (
                datetime.now() + timedelta(days=2)
            ).strftime("%Y-%m-%d"),
            "events": [
                {
                    "timestamp": (
                        datetime.now() - timedelta(days=1)
                    ).strftime("%Y-%m-%d %H:%M"),
                    "location": "Origin Facility",
                    "status": "Picked Up"
                },
                {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "location": "Customs",
                    "status": "In Clearance"
                }
            ]
        }

    # -----------------------------------------
    # Customs Portal Submission
    # -----------------------------------------
    def submit_to_customs_portal(self, shipment_data, format_type="xml"):
        """
        Simulates submitting customs declaration to external portal
        """
        shipment_id = shipment_data.get("shipment_id", "UNKNOWN")

        print(f"📤 Submitting shipment {shipment_id} to customs portal...")

        payload = {
            "submission_id": f"SUB-{int(time.time())}",
            "shipment_id": shipment_id,
            "declarant": "AI Customs Assistant",
            "declaration_data": {
                "hs_code": shipment_data.get("hs_code"),
                "value": shipment_data.get("total_value"),
                "origin": shipment_data.get("country_of_origin")
            },
            "format": format_type,
            "timestamp": datetime.now().isoformat()
        }

        submission_response = {
            "success": True,
            "portal_acknowledgment_id": f"ACK-{random.randint(10000,99999)}",
            "message": "Declaration accepted for processing by customs.",
            "submitted_payload": payload
        }

        print(f"✅ Submission successful. ACK ID: {submission_response['portal_acknowledgment_id']}")

        return submission_response


# -----------------------------------------
# 1.2 Submission Layer Enhancement (Critical)
# -----------------------------------------
class CustomsPortalAPI:
    def __init__(self):
        # Support for different countries' portals
        self.portals = {
            "INDIA": {
                "url": "https://www.icegate.gov.in/api/",
                "format": "xml",
                "auth_method": "digital_signature"
            },
            "USA": {
                "url": "https://ace.cbp.gov/api/",
                "format": "json",
                "auth_method": "api_key"
            },
            "EU": {
                "url": "https://ec.europa.eu/taxation_customs/api/",
                "format": "xml",
                "auth_method": "eori"
            }
        }
    
    def format_for_country(self, shipment_data, country):
        """Format document according to country requirements"""
        if country == "INDIA":
            return self.format_icegate(shipment_data)
        elif country == "USA":
            return self.format_ace(shipment_data)
        else:
            return self.format_wco(shipment_data)  # World Customs Org standard
    
    def format_icegate(self, shipment_data):
        """Format for Indian ICEGATE portal"""
        return {
            "format": "xml",
            "data": {
                "declaration": {
                    "header": {
                        "icegate_id": "ICE" + datetime.now().strftime("%Y%m%d%H%M%S"),
                        "declaration_date": datetime.now().strftime("%Y-%m-%d"),
                        "declarant": shipment_data.get("declarant", "AI Customs Assistant")
                    },
                    "shipment": {
                        "shipment_id": shipment_data.get("shipment_id"),
                        "hs_code": shipment_data.get("hs_code"),
                        "description": shipment_data.get("description"),
                        "value": {
                            "amount": shipment_data.get("total_value"),
                            "currency": shipment_data.get("currency", "INR")
                        },
                        "origin": shipment_data.get("country_of_origin"),
                        "destination": shipment_data.get("destination_country"),
                        "weight": shipment_data.get("weight"),
                        "importer": shipment_data.get("importer_details", {})
                    }
                }
            }
        }
    
    def format_ace(self, shipment_data):
        """Format for US ACE portal"""
        return {
            "format": "json",
            "data": {
                "entry_number": "ENT" + datetime.now().strftime("%Y%m%d%H%M%S"),
                "filing_date": datetime.now().strftime("%Y-%m-%d"),
                "importer": shipment_data.get("importer_details", {}),
                "consignee": shipment_data.get("consignee_details", {}),
                "goods": [
                    {
                        "hs_code": shipment_data.get("hs_code"),
                        "description": shipment_data.get("description"),
                        "quantity": shipment_data.get("quantity", 1),
                        "value": shipment_data.get("total_value"),
                        "country_of_origin": shipment_data.get("country_of_origin")
                    }
                ],
                "transport": {
                    "mode": shipment_data.get("transport_mode", "air"),
                    "carrier": shipment_data.get("carrier")
                }
            }
        }
    
    def format_wco(self, shipment_data):
        """Format according to World Customs Organization standards"""
        return {
            "format": "xml",
            "data": {
                "wco:Declaration": {
                    "@xmlns:wco": "urn:wco:datamodel:WCO:Declaration:1",
                    "wco:DeclarationHeader": {
                        "wco:ID": "DEC" + datetime.now().strftime("%Y%m%d%H%M%S"),
                        "wco:IssueDateTime": datetime.now().isoformat()
                    },
                    "wco:Consignment": {
                        "wco:GoodsItem": [
                            {
                                "wco:HS Code": shipment_data.get("hs_code"),
                                "wco:GoodsDescription": shipment_data.get("description"),
                                "wco:CustomsValue": {
                                    "wco:Amount": shipment_data.get("total_value"),
                                    "wco:CurrencyCode": shipment_data.get("currency", "USD")
                                }
                            }
                        ]
                    }
                }
            }
        }
    
    def submit_with_tracking(self, shipment_data, country):
        """Submit and return tracking ID"""
        print(f"📤 Submitting to {country} customs portal...")
        
        # Format document according to country requirements
        formatted = self.format_for_country(shipment_data, country)
        
        # Simulate API submission delay
        time.sleep(0.5)
        
        # Generate submission ID
        submission_id = f"ACK-{datetime.now().strftime('%Y%m%d%H%M%S')}-{random.randint(1000,9999)}"
        
        # In hackathon, simulate with realistic response
        response = {
            "submission_id": submission_id,
            "portal": country,
            "portal_details": self.portals.get(country, {}),
            "status": "accepted",
            "estimated_processing": "2-4 hours",
            "submission_timestamp": datetime.now().isoformat(),
            "tracking_url": f"https://demo.portal.com/track/{shipment_data.get('shipment_id', submission_id)}",
            "format_used": formatted.get("format", "xml"),
            "acknowledgment": {
                "received": True,
                "validation": "passed",
                "queue_position": random.randint(1, 50)
            }
        }
        
        print(f"✅ {country} customs submission successful. ID: {submission_id}")
        
        return response
    
    def get_portal_status(self, submission_id, country):
        """Check status of submission with customs portal"""
        portal_info = self.portals.get(country, {})
        
        # Simulate status check
        statuses = ["received", "processing", "cleared", "hold"]
        current_status = random.choice(statuses)
        
        return {
            "submission_id": submission_id,
            "portal": country,
            "status": current_status,
            "last_updated": datetime.now().isoformat(),
            "portal_url": portal_info.get("url"),
            "estimated_completion": (
                datetime.now() + timedelta(hours=random.randint(2, 24))
            ).strftime("%Y-%m-%d %H:%M"),
            "messages": [
                "Document validation complete",
                "Awaiting customs officer review"
            ] if current_status == "processing" else [
                "Cleared by customs"
            ] if current_status == "cleared" else [
                "Additional documentation required"
            ] if current_status == "hold" else [
                "Submission received"
            ]
        }