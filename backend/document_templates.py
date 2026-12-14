# document_templates.py
class CountryTemplates:
    @staticmethod
    def get_invoice_template(country):
        templates = {
            "INDIA": {
                "required_fields": ["IEC Code", "GSTIN", "RCMC Number"],
                "format": "pdf",
                "language": "English/Hindi"
            },
            "USA": {
                "required_fields": ["EIN", "NAICS Code", "ISF Filing"],
                "format": "xml",
                "language": "English"
            },
            "CHINA": {
                "required_fields": ["Customs Registration", "CIQ Code"],
                "format": "pdf",
                "language": "Chinese/English"
            }
        }
        return templates.get(country, templates["USA"])