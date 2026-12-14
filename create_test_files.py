import pandas as pd
from fpdf import FPDF
import zipfile
import os

# ==================== PDF CLASS ====================
class PDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 12)
        self.cell(0, 10, 'COMMERCIAL INVOICE', 0, 1, 'C')
        self.ln(5)
    
    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')
    
    def create_invoice(self, title, data_dict, items_list=None):
        self.add_page()
        self.set_font('Arial', 'B', 10)
        self.cell(0, 10, title, 0, 1, 'L')
        self.ln(5)
        
        self.set_font('Arial', '', 10)
        for key, value in data_dict.items():
            self.cell(0, 8, f"{key}: {value}", 0, 1)
        
        if items_list:
            self.ln(5)
            self.set_font('Arial', 'B', 10)
            self.cell(0, 10, 'Line Items:', 0, 1)
            self.set_font('Arial', '', 9)
            for item in items_list:
                self.cell(0, 6, item, 0, 1)

# ==================== TEST 6: Multiple Countries & Trade Agreements ====================
def create_test6():
    print("Creating Test 6: Multiple Countries...")
    
    pdf = PDF()
    data = {
        'Invoice #': 'INV-MULTI-2024-006',
        'Date': '2024-03-20',
        'Importer': 'Global Trade Inc, Singapore',
        'Total Invoice Value': '$80,000 USD',
        'Incoterms': 'FOB Singapore'
    }
    
    items = [
        '1. Product: Laptop Computers - Dell XPS 15 | Origin: USA | Qty: 50 | Unit: $1,200 | Total: $60,000',
        '2. Product: Smartphone Cases (Leather) | Origin: India | Qty: 1,000 | Unit: $8 | Total: $8,000',
        '3. Product: USB-C Cables (2m) | Origin: China | Qty: 2,000 | Unit: $3 | Total: $6,000',
        '4. Product: Wireless Mouse | Origin: Vietnam | Qty: 500 | Unit: $12 | Total: $6,000'
    ]
    
    pdf.create_invoice('MULTI-COUNTRY SHIPMENT', data, items)
    pdf.output('test6_multi_country.pdf')
    print("✅ Test 6 created: test6_multi_country.pdf")

# ==================== TEST 7: Medical Equipment ====================
def create_test7():
    print("Creating Test 7: Medical Equipment...")
    
    pdf = PDF()
    data = {
        'Invoice #': 'MED-2024-007',
        'Date': '2024-03-21',
        'Consignee': 'City Hospital, Chennai',
        'Country of Origin': 'Germany',
        'Total Value': '$103,000 USD',
        'Incoterms': 'DDP Chennai',
        'Weight': '450 kg',
        'Temperature': 'Controlled (15-25°C)'
    }
    
    items = [
        '1. Digital X-Ray Machine - Model DR-2000 | HS Code: 9022 | Qty: 1 | Price: $75,000',
        '2. Patient Monitor - 5-parameter | Qty: 10 | Unit: $2,500 | Total: $25,000',
        '3. Surgical Gloves (Sterile) - Box of 100 | Qty: 200 | Unit: $15 | Total: $3,000'
    ]
    
    pdf.create_invoice('MEDICAL EQUIPMENT INVOICE', data, items)
    pdf.output('test7_medical_equipment.pdf')
    print("✅ Test 7 created: test7_medical_equipment.pdf")

# ==================== TEST 8: Sample Invoice with Errors ====================
def create_test8():
    print("Creating Test 8: Invoice with Errors...")
    
    # Create Excel with errors
    df_error = pd.DataFrame({
        'Product': ['iPhone 15 Pro Max', 'Samsung TV 55 inch', ''],
        'Quantity': ['', '5', '100'],
        'Price': ['$999', '', '$5'],
        'Total': ['', '', '$500'],
        'Origin': ['', 'Korea', '']
    })
    df_error.to_excel('test8_invoice_errors.xlsx', index=False)
    
    # Also create a PDF version
    pdf = PDF()
    data = {
        'Invoice #': 'ERR-2024-008',
        'Note': 'SAMPLE WITH MISSING FIELDS - FOR TESTING',
        'Warning': 'This invoice contains incomplete data'
    }
    
    items = [
        '1. Product: iPhone 15 Pro Max | Quantity: [MISSING] | Price: $999',
        '2. Product: Samsung TV 55 inch | Quantity: 5 | Price: [MISSING]',
        '3. Product: [MISSING] | Quantity: 100 | Price: $5 | Total: $500'
    ]
    
    pdf.create_invoice('INCOMPLETE INVOICE - TEST DATA', data, items)
    pdf.output('test8_invoice_errors.pdf')
    print("✅ Test 8 created: test8_invoice_errors.xlsx and test8_invoice_errors.pdf")

# ==================== TEST 9: Food Products & Perishables ====================
def create_test9():
    print("Creating Test 9: Food Products...")
    
    pdf = PDF()
    data = {
        'Invoice #': 'FOOD-2024-009',
        'Date': '2024-03-22',
        'Exporter': 'FreshFarm Exports, Kenya',
        'Importer': 'SpiceMart, Dubai',
        'Country of Origin': 'Kenya',
        'Total Value': '$6,950 USD',
        'Incoterms': 'FOB Mombasa',
        'Temperature': '2-4°C (Reefer Container Required)',
        'Gross Weight': '1,000 kg'
    }
    
    items = [
        '1. Fresh Avocados - Grade A | Quantity: 500 kg | Unit: $3.50/kg | Total: $1,750',
        '2. Dried Mango Slices | Quantity: 200 kg | Unit: $8.00/kg | Total: $1,600',
        '3. Coffee Beans - Arabica | Quantity: 300 kg | Unit: $12.00/kg | Total: $3,600'
    ]
    
    pdf.create_invoice('PERISHABLE GOODS INVOICE', data, items)
    pdf.output('test9_food_products.pdf')
    
    # Create packing list separately
    df_packing = pd.DataFrame({
        'Item': ['Avocados', 'Dried Mango', 'Coffee Beans'],
        'Packaging': ['Ventilated Cartons', 'Vacuum Bags', 'Grain-Pro Bags'],
        'Quantity': [500, 200, 300],
        'Unit': ['kg', 'kg', 'kg'],
        'Temperature': ['4°C', 'Ambient', 'Ambient']
    })
    df_packing.to_excel('test9_packing_list.xlsx', index=False)
    print("✅ Test 9 created: test9_food_products.pdf and test9_packing_list.xlsx")

# ==================== TEST 10: Complete Shipment with All Documents ====================
def create_test10():
    print("Creating Test 10: Complete Shipment Package...")
    
    # Create main invoice
    pdf = PDF()
    data = {
        'Invoice #': 'EXP-2024-056',
        'Date': '2024-03-23',
        'Buyer': 'AutoParts Ltd, Detroit, USA',
        'Seller': 'Precision Components, Pune, India',
        'Total Invoice': '$150,000 USD',
        'Origin': 'India',
        'Incoterms': 'CIF Detroit',
        'Total Weight': '3,200 kg',
        'Container': '2 x 40ft HC'
    }
    
    items = [
        '1. Automotive Brake Pads (Ceramic) | HS Code: 8708 | Qty: 2,000 sets | Unit: $45 | Total: $90,000',
        '2. Brake Rotors (Drilled/Slotted) | HS Code: 8708 | Qty: 500 sets | Unit: $120 | Total: $60,000'
    ]
    
    pdf.create_invoice('AUTOMOTIVE PARTS INVOICE', data, items)
    pdf.output('test10_invoice.pdf')
    
    # Create packing list
    df_packing = pd.DataFrame({
        'Package': ['Pallet 1-20', 'Pallet 21-35', 'Pallet 36-50'],
        'Contents': ['Brake Pads - 100 sets/pallet', 'Brake Rotors - 15 sets/pallet', 'Mixed Parts'],
        'Quantity': ['2,000 sets', '500 sets', 'Various'],
        'Weight (kg)': [1200, 1500, 500],
        'Dimensions': ['120x100x120 cm', '120x100x100 cm', 'Various']
    })
    df_packing.to_excel('test10_packing_list.xlsx', index=False)
    
    # Create certificate of origin
    pdf_co = PDF()
    co_data = {
        'Certificate of Origin': '',
        'Country of Origin': 'India',
        'Trade Agreement': 'US-India Trade Preferences',
        'Exporter': 'Precision Components, Pune',
        'Importer': 'AutoParts Ltd, Detroit',
        'Goods': 'Automotive Brake Components',
        'Value': '$150,000 USD',
        'Date': '2024-03-23'
    }
    pdf_co.create_invoice('CERTIFICATE OF ORIGIN', co_data, None)
    pdf_co.output('test10_certificate_of_origin.pdf')
    
    # Create bill of lading
    pdf_bl = PDF()
    bl_data = {
        'BILL OF LADING': '',
        'Shipper': 'Precision Components, Pune, India',
        'Consignee': 'AutoParts Ltd, Detroit, USA',
        'Vessel': 'MV Ocean Carrier',
        'Port of Loading': 'Nhava Sheva, India',
        'Port of Discharge': 'Detroit, USA',
        'Container Nos': 'MSKU 1234567, MSKU 7654321',
        'Seal Nos': 'SN12345, SN54321',
        'Gross Weight': '3,450 kg',
        'Measurement': '65 CBM'
    }
    pdf_bl.create_invoice('BILL OF LADING', bl_data, None)
    pdf_bl.output('test10_bill_of_lading.pdf')
    
    # Create ZIP file with all documents
    with zipfile.ZipFile('test10_complete_shipment.zip', 'w') as zipf:
        zipf.write('test10_invoice.pdf')
        zipf.write('test10_packing_list.xlsx')
        zipf.write('test10_certificate_of_origin.pdf')
        zipf.write('test10_bill_of_lading.pdf')
    
    print("✅ Test 10 created: Complete shipment package with all documents")
    print("   - test10_invoice.pdf")
    print("   - test10_packing_list.xlsx")
    print("   - test10_certificate_of_origin.pdf")
    print("   - test10_bill_of_lading.pdf")
    print("   - test10_complete_shipment.zip")

# ==================== CREATE ALL TEST FILES ====================
def create_all_tests():
    print("=" * 60)
    print("🚀 Creating ALL 10 Test Files for AI Customs Assistant")
    print("=" * 60)
    
    # Tests 1-5 (from previous)
    print("\n📁 Creating Tests 1-5...")
    
    # Test 1
    pdf = PDF()
    data = {
        'Product': 'Wireless Bluetooth Headphones',
        'Quantity': '500',
        'Total Value': '12750 USD',
        'Country': 'China',
        'Incoterms': 'FOB Shenzhen',
        'Weight': '125 kg'
    }
    pdf.create_invoice('ELECTRONICS INVOICE', data)
    pdf.output('test1_electronics.pdf')
    print("✅ Test 1: test1_electronics.pdf")
    
    # Test 2
    df = pd.DataFrame({
        'Product': ['Toy Cars (Set of 6)', 'Soft Toys - Teddy Bears', 'Board Games (Chess)'],
        'Quantity': [200, 150, 50],
        'Unit Price': [3.20, 5.50, 8.00],
        'Total': [640, 825, 400]
    })
    df.to_excel('test2_toys.xlsx', index=False)
    print("✅ Test 2: test2_toys.xlsx")
    
    # Test 3
    pdf = PDF()
    data = {
        'Product': 'Hunting Knives with Sheath',
        'Quantity': '50',
        'Total Value': '2250 USD',
        'Country': 'Pakistan',
        'Weight': '30 kg'
    }
    pdf.create_invoice('RESTRICTED ITEMS', data)
    pdf.output('test3_knives.pdf')
    print("✅ Test 3: test3_knives.pdf")
    
    # Test 4
    df2 = pd.DataFrame({
        'Product': ['Cotton T-Shirts', 'Denim Jeans', 'Casual Shirts'],
        'Quantity': [100, 80, 120],
        'Weight (kg)': [15, 25, 20],
        'Carton': ['Carton 1', 'Carton 2', 'Carton 3']
    })
    df2.to_csv('test4_packing_list.csv', index=False)
    print("✅ Test 4: test4_packing_list.csv")
    
    # Test 5
    df3 = pd.DataFrame({
        'Item': ['CNC Milling Machine - Model XK7132', 'Industrial Cooling System', 'Spare Parts Kit'],
        'Quantity': [1, 2, 5],
        'Unit Price': [45000, 3200, 150],
        'Total': [45000, 6400, 750]
    })
    df3.to_excel('test5_machinery.xlsx', index=False)
    print("✅ Test 5: test5_machinery.xlsx")
    
    # Tests 6-10
    print("\n📁 Creating Tests 6-10...")
    create_test6()
    create_test7()
    create_test8()
    create_test9()
    create_test10()
    
    print("\n" + "=" * 60)
    print("✅ ALL 10 TEST CASES CREATED SUCCESSFULLY!")
    print("=" * 60)
    print("\n📂 Test files are in current directory:")
    print("   test1_electronics.pdf")
    print("   test2_toys.xlsx") 
    print("   test3_knives.pdf")
    print("   test4_packing_list.csv")
    print("   test5_machinery.xlsx")
    print("   test6_multi_country.pdf")
    print("   test7_medical_equipment.pdf")
    print("   test8_invoice_errors.xlsx & .pdf")
    print("   test9_food_products.pdf & packing list")
    print("   test10_complete_shipment.zip (all documents)")
    print("\n📊 Ready for testing! Upload each file to verify your system.")

# ==================== RUN SCRIPT ====================
if __name__ == "__main__":
    # Install required packages if not already installed
    try:
        create_all_tests()
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\n💡 Make sure required packages are installed:")
        print("   pip install fpdf pandas openpyxl")