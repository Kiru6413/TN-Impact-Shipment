from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle
import os
import json
import xml.etree.ElementTree as ET
from datetime import datetime

OUTPUT_FOLDER = "outputs"
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def generate_document(filename, title, data, user_email, format_type="pdf"):
    """Generate document in multiple formats"""
    safe_email = user_email.replace('@', '_').replace('.', '_')
    
    if format_type == "pdf":
        return generate_pdf_document(filename, title, data, safe_email)
    elif format_type == "xml":
        return generate_xml_document(filename, data, safe_email)
    elif format_type == "json":
        return generate_json_document(filename, data, safe_email)
    else:
        return generate_pdf_document(filename, title, data, safe_email)

def generate_pdf_document(filename, title, data, safe_email):
    """Generate PDF document with table formatting"""
    filename = f"{safe_email}_{filename}"
    path = os.path.join(OUTPUT_FOLDER, filename)
    
    c = canvas.Canvas(path, pagesize=A4)
    width, height = A4

    # Header
    c.setFont("Helvetica-Bold", 20)
    c.drawString(50, height - 50, title)
    
    # Company info
    c.setFont("Helvetica", 10)
    c.drawString(50, height - 80, "AI Customs Assistant - Generated Document")
    c.drawString(50, height - 95, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Line separator
    c.line(50, height - 110, width - 50, height - 110)
    
    # Prepare table data
    table_data = []
    for key, value in data.items():
        if not isinstance(value, list):
            table_data.append([key.replace('_', ' ').title(), str(value)])
    
    # Create table
    table = Table(table_data, colWidths=[150, 300])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))
    
    # Draw table
    table.wrapOn(c, width, height)
    table.drawOn(c, 50, height - 250)
    
    # Footer with warnings if any
    if "compliance_warnings" in data and data["compliance_warnings"]:
        y_position = height - 350
        c.setFont("Helvetica-Bold", 12)
        c.setFillColorRGB(1, 0, 0)  # Red
        c.drawString(50, y_position, "⚠️ COMPLIANCE WARNINGS:")
        c.setFont("Helvetica", 10)
        y_position -= 20
        for warning in data["compliance_warnings"]:
            c.drawString(50, y_position, f"• {warning}")
            y_position -= 15
    
    c.save()
    return path

def generate_xml_document(filename, data, safe_email):
    """Generate XML for electronic filing"""
    filename = f"{safe_email}_{filename.replace('.pdf', '.xml')}"
    path = os.path.join(OUTPUT_FOLDER, filename)
    
    root = ET.Element("CustomsDeclaration")
    root.set("generated", datetime.now().isoformat())
    root.set("version", "1.0")
    
    for key, value in data.items():
        if value and key not in ['compliance_warnings']:
            elem = ET.SubElement(root, key.replace(' ', '_'))
            elem.text = str(value)
    
    tree = ET.ElementTree(root)
    tree.write(path, encoding='utf-8', xml_declaration=True)
    return path

def generate_json_document(filename, data, safe_email):
    """Generate JSON for API integration"""
    filename = f"{safe_email}_{filename.replace('.pdf', '.json')}"
    path = os.path.join(OUTPUT_FOLDER, filename)
    
    output_data = {
        "metadata": {
            "generated": datetime.now().isoformat(),
            "version": "1.0",
            "document_type": filename.split('_')[-1].replace('.json', '')
        },
        "shipment_data": data
    }
    
    with open(path, 'w') as f:
        json.dump(output_data, f, indent=2)
    
    return path

def generate_invoice(data, user_email, format_type="pdf"):
    return generate_document("invoice.pdf", "Commercial Invoice", data, user_email, format_type)

def generate_packing_list(data, user_email, format_type="pdf"):
    return generate_document("packing_list.pdf", "Packing List", data, user_email, format_type)

def generate_customs_declaration(data, user_email, format_type="pdf"):
    return generate_document("customs_declaration.pdf", "Customs Declaration", data, user_email, format_type)

def generate_all_formats(data, user_email):
    """Generate all document formats at once"""
    results = {}
    for format_type in ["pdf", "xml", "json"]:
        results[f"invoice_{format_type}"] = generate_invoice(data, user_email, format_type)
        results[f"packing_{format_type}"] = generate_packing_list(data, user_email, format_type)
        results[f"customs_{format_type}"] = generate_customs_declaration(data, user_email, format_type)
    return results