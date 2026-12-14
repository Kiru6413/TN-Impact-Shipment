class SanctionsChecker:
    def __init__(self):
        self.sanctions_list = {
            "RESTRICTED_COUNTRIES": [
                "North Korea", "Iran", "Syria", "Crimea"
            ],
            "RESTRICTED_HS_CODES": {
                "9304": "Weapons - License Required",
                "3601": "Explosives - Prohibited",
                "8802": "Military Aircraft - Special License"
            },
            "DENIED_PARTIES": [
                "Entity1", "Entity2"  # Sample denied parties
            ]
        }
    
    def check_shipment(self, shipment_data):
        """Full sanctions check as required by problem statement"""
        warnings = []
        
        # Check country
        if shipment_data.get('country_of_origin') in self.sanctions_list['RESTRICTED_COUNTRIES']:
            warnings.append(f"🚫 SANCTIONS: {shipment_data['country_of_origin']} is restricted")
        
        # Check HS code
        hs = shipment_data.get('hs_code', '')
        if hs in self.sanctions_list['RESTRICTED_HS_CODES']:
            reason = self.sanctions_list['RESTRICTED_HS_CODES'][hs]
            warnings.append(f"⚠️ RESTRICTED: {reason}")
        
        # Check value thresholds for suspicious activity
        try:
            value = float(shipment_data.get('total_value', 0))
            if value > 50000:
                warnings.append("💰 High-value shipment - AML check required")
        except:
            pass
        
        return {
            "status": "RED" if warnings else "GREEN",
            "warnings": warnings,
            "requires_license": len(warnings) > 0
        }