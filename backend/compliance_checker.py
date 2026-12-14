import json

def load_country_rules(country):
    """Load rules specific to a country"""
    try:
        with open("backend/compliance_rules.json") as f:
            all_rules = json.load(f)
        
        # Get country-specific rules or use global defaults
        country_rules = all_rules.get("countries", {}).get(country, all_rules.get("global", {}))
        
        # Merge with global rules
        global_rules = all_rules.get("global", {})
        for key in global_rules:
            if key not in country_rules:
                country_rules[key] = global_rules[key]
        
        return country_rules
    except FileNotFoundError:
        return get_default_rules()

def get_default_rules():
    """Default rules if file not found"""
    return {
        "banned_hs_codes": ["9304", "3601"],
        "value_limit_usd": 2000,
        "license_required_hs": ["8517"],
        "restricted_origins": ["Country X", "Country Y"],
        "document_requirements": {
            "invoice": True,
            "packing_list": True,
            "cert_of_origin": False
        }
    }

def run_compliance_checks(data):
    """Run compliance checks with country-specific rules"""
    country = data.get("country_of_origin", "Unknown")
    rules = load_country_rules(country)

    warnings = []
    status = "GREEN"

    hs_code = data.get("hs_code", "")
    try:
        value = float(data.get("total_value", 0))
    except ValueError:
        value = 0
        warnings.append("⚠️ Invalid value format")
        status = "YELLOW"

    # Banned product check
    if hs_code in rules.get("banned_hs_codes", []):
        warnings.append("❌ BANNED PRODUCT - This HS code is prohibited for import/export")
        status = "RED"

    # Value limit check
    if value > rules.get("value_limit_usd", 2000):
        warnings.append(f"⚠️ Value exceeds {rules.get('value_limit_usd', 2000)} USD threshold - Additional documentation may be required")
        if status != "RED":
            status = "YELLOW"

    # License check
    if hs_code in rules.get("license_required_hs", []):
        warnings.append("📜 LICENSE REQUIRED - Import/Export license needed for this HS code")
        if status == "GREEN":
            status = "YELLOW"

    # Restricted origin check
    origin = data.get("country_of_origin", "")
    if origin in rules.get("restricted_origins", []):
        warnings.append(f"🚫 RESTRICTED ORIGIN - Shipments from {origin} require special approval")
        status = "RED"

    # Document completeness check
    missing_docs = []
    for doc, required in rules.get("document_requirements", {}).items():
        if required and not data.get(doc):
            missing_docs.append(doc.replace('_', ' ').title())
    
    if missing_docs:
        warnings.append(f"📄 MISSING DOCUMENTS: {', '.join(missing_docs)}")
        if status == "GREEN":
            status = "YELLOW"

    return {
        "compliance_status": status,
        "warnings": warnings,
        "country_specific_notes": f"Rules applied for {country}"
    }