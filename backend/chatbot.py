# backend/chatbot.py
import json
import re
from datetime import datetime
from difflib import SequenceMatcher

class CustomsChatbot:
    def __init__(self):
        self.name = "AI Customs Assistant Bot"
        self.context = {}  # Store conversation context
        self.load_knowledge_base()
    
    def load_knowledge_base(self):
        """Load knowledge base from files"""
        self.knowledge = {
            "hs_code": {
                "keywords": ["hs code", "hs code?", "tariff", "classification", "what is hs", "how to find hs"],
                "response": "HS codes (Harmonized System codes) are 6-10 digit numbers used to classify products for customs. They determine duty rates and regulatory requirements. You can upload your invoice and our AI will suggest the correct HS code with confidence scores.",
                "follow_up": "Would you like to know the HS code for a specific product? Just tell me the product name!"
            },
            "duty": {
                "keywords": ["duty", "tax", "customs duty", "import duty", "how much duty", "tariff rate"],
                "response": "Customs duties vary by:\n• HS Code of the product\n• Country of origin\n• Trade agreements (FTA, GSTP)\n• Product value\n\nUpload your invoice for an instant duty estimate with confidence intervals.",
                "follow_up": "Which country are you importing to? I can give you estimated rates."
            },
            "document": {
                "keywords": ["document", "invoice", "packing list", "what documents", "paperwork", "required documents"],
                "response": "Common customs documents include:\n• Commercial Invoice\n• Packing List\n• Bill of Lading/Air Waybill\n• Certificate of Origin\n• Import License (for restricted items)\n\nOur system automatically generates all these documents from your uploaded files.",
                "follow_up": "Upload your files and we'll generate all documents automatically!"
            },
            "clearance": {
                "keywords": ["clearance", "how long", "time", "delay", "processing time", "customs hold"],
                "response": "Customs clearance typically takes:\n• USA: 1-3 days\n• EU: 1-2 days\n• India: 3-5 days\n• China: 2-4 days\n\nOur AI system helps reduce delays by ensuring 100% accurate documentation.",
                "follow_up": "Track your shipment in real-time from the Tracking page!"
            },
            "restricted": {
                "keywords": ["restricted", "banned", "prohibited", "license", "can't ship", "not allowed"],
                "response": "Restricted items vary by country. Common restrictions:\n• Weapons/firearms\n• Hazardous materials\n• Endangered species products\n• Certain electronics\n• Controlled substances\n\nOur compliance checker automatically flags restricted items.",
                "follow_up": "Upload your invoice and we'll check for any restrictions!"
            },
            "value": {
                "keywords": ["value", "worth", "price", "cost", "valuation", "how much"],
                "response": "Customs valuation is based on:\n• Transaction value (price paid)\n• Insurance & freight costs\n• Royalties/licensing fees\n• Assists (free materials)\n\nHigh-value shipments (> $10,000) require expert review in our system.",
                "follow_up": "Our system automatically calculates total landed cost including duties."
            },
            "tracking": {
                "keywords": ["track", "where is", "status", "shipment status", "tracking number", "location"],
                "response": "You can track your shipment in real-time:\n1. Go to Tracking page\n2. Enter your Shipment ID\n3. View timeline with events\n\nEach shipment gets a unique tracking ID like SHIP-XXXXXXXXXX",
                "follow_up": "Would you like me to check the status of a specific shipment?"
            },
            "compliance": {
                "keywords": ["compliance", "warning", "alert", "red flag", "problem", "issue"],
                "response": "Compliance checks verify:\n• Correct HS classification\n• Complete documentation\n• Value accuracy\n• Restricted items\n• Country-specific rules\n\nOur system shows GREEN (good), YELLOW (caution), or RED (action needed) status.",
                "follow_up": "Upload your documents to see compliance status instantly!"
            },
            "help": {
                "keywords": ["help", "how to", "what can", "support", "guide", "tutorial"],
                "response": "I can help you with:\n• 📦 HS Code classification\n• 💰 Duty estimates\n• 📄 Document generation\n• 🚚 Shipment tracking\n• ⚠️ Compliance checks\n• 📊 Analytics\n\nJust ask me anything about customs and shipping!",
                "follow_up": "What would you like to know more about?"
            },
            "greeting": {
                "keywords": ["hi", "hello", "hey", "good morning", "good afternoon", "namaste", "vanakkam"],
                "response": "👋 Hello! I'm your AI Customs Assistant. How can I help you today? You can ask me about HS codes, duties, documents, tracking, or compliance.",
                "follow_up": "Try asking: 'What is HS code?' or 'How much duty for electronics?'"
            },
            "thanks": {
                "keywords": ["thank", "thanks", "thank you", "thx", "appreciate"],
                "response": "You're welcome! 😊 Is there anything else I can help you with?",
                "follow_up": "Feel free to ask more questions anytime!"
            }
        }
        
        # Load HS codes for specific product queries
        try:
            with open('backend/hs_dataset.json', 'r') as f:
                self.hs_data = json.load(f)
        except:
            self.hs_data = []
    
    def answer_query(self, question, user_email=None, context=None):
        """Main method to answer user questions"""
        if not question:
            return {
                "answer": "Please ask a question about customs, shipping, or documentation.",
                "confidence": 0,
                "suggestions": ["What is HS code?", "How to track shipment?", "Required documents?"]
            }
        
        question_lower = question.lower()
        
        # Store context if provided
        if user_email:
            if user_email not in self.context:
                self.context[user_email] = []
            self.context[user_email].append({
                "question": question,
                "timestamp": datetime.now().isoformat()
            })
            # Keep last 10 messages
            if len(self.context[user_email]) > 10:
                self.context[user_email] = self.context[user_email][-10:]
        
        # Check for specific product HS code query
        if "hs code for" in question_lower or "what is the hs code of" in question_lower:
            return self.handle_product_hs_query(question)
        
        # Check for duty on specific product
        if "duty for" in question_lower or "duty on" in question_lower:
            return self.handle_duty_query(question)
        
        # Check for shipment status
        if "track" in question_lower and ("ship" in question_lower or "shipment" in question_lower):
            return self.handle_tracking_query(question, user_email)
        
        # Find best matching topic
        best_match = None
        best_score = 0
        
        for topic, data in self.knowledge.items():
            for keyword in data["keywords"]:
                score = SequenceMatcher(None, question_lower, keyword).ratio()
                if keyword in question_lower:
                    score += 0.3  # Boost for exact match
                if score > best_score:
                    best_score = score
                    best_match = topic
        
        # If good match found
        if best_match and best_score > 0.3:
            topic_data = self.knowledge[best_match]
            return {
                "answer": topic_data["response"],
                "follow_up": topic_data.get("follow_up", ""),
                "confidence": round(min(best_score * 100, 95)),
                "topic": best_match,
                "suggestions": self.get_suggestions(best_match)
            }
        
        # Default response
        return {
            "answer": "I'm not sure about that. Could you please rephrase? I can help with HS codes, duties, documents, tracking, and compliance.",
            "confidence": 30,
            "suggestions": [
                "What is HS code?",
                "How much duty for electronics?",
                "What documents needed?",
                "Track my shipment",
                "Compliance check help"
            ]
        }
    
    def handle_product_hs_query(self, question):
        """Handle queries about HS code for specific products"""
        # Extract product name
        product_match = re.search(r"(?:hs code for|hs code of|what is the hs code of|what's the hs code for)\s+(.+)", question, re.IGNORECASE)
        
        if product_match:
            product = product_match.group(1).strip()
            
            # Search in HS dataset
            matches = []
            for item in self.hs_data:
                for keyword in item.get("keywords", []):
                    if keyword.lower() in product.lower():
                        matches.append(item)
                        break
            
            if matches:
                best = matches[0]
                answer = f"Based on '{product}', the suggested HS code is **{best['hs_code']}** - {best.get('description', '')}.\n\n"
                answer += f"Confidence: High (based on keyword matching)\n"
                answer += f"Typical duty rates: Check country-specific rates in the system."
                
                return {
                    "answer": answer,
                    "follow_up": f"Upload an invoice for this product to get exact classification with confidence score!",
                    "confidence": 85,
                    "topic": "hs_code",
                    "hs_code": best['hs_code']
                }
            else:
                return {
                    "answer": f"I couldn't find an exact match for '{product}'. Try uploading an invoice - our AI will suggest the correct HS code.",
                    "confidence": 40,
                    "suggestions": ["Upload invoice", "Check similar products", "Contact support"]
                }
        
        return self.answer_query("hs code")  # Fallback
    
    def handle_duty_query(self, question):
        """Handle queries about duty rates"""
        # Extract product/country
        country_match = re.search(r"(?:to|in|for)\s+([A-Za-z\s]+)", question)
        country = country_match.group(1).strip() if country_match else "your country"
        
        return {
            "answer": f"Duty rates for {country} depend on the HS code. For example:\n• Electronics: 0-15%\n• Textiles: 10-20%\n• Machinery: 0-8%\n\nUpload your invoice for an exact calculation with confidence intervals.",
            "follow_up": "Would you like to know about trade agreements that might reduce duties?",
            "confidence": 70,
            "topic": "duty"
        }
    
    def handle_tracking_query(self, question, user_email):
        """Handle tracking queries"""
        # Extract shipment ID if present
        ship_match = re.search(r"(SHIP-\d+)", question)
        
        if ship_match:
            ship_id = ship_match.group(1)
            return {
                "answer": f"You can track shipment {ship_id} on the Tracking page. Enter this ID to see real-time status and timeline.",
                "follow_up": "Would you like me to open the tracking page for you?",
                "confidence": 90,
                "topic": "tracking",
                "shipment_id": ship_id
            }
        else:
            return {
                "answer": "To track a shipment, go to the Tracking page and enter your Shipment ID (like SHIP-1234567890). All your shipments are listed there.",
                "follow_up": "Your recent shipments are shown on the dashboard. Click 'Track Shipments' to see details.",
                "confidence": 80,
                "topic": "tracking"
            }
    
    def get_suggestions(self, current_topic):
        """Get related suggestions based on current topic"""
        suggestions_map = {
            "hs_code": ["How to find HS code?", "Duty rates for electronics", "What if HS code wrong?"],
            "duty": ["Calculate duty", "Trade agreements", "Value declaration"],
            "document": ["Generate invoice", "Packing list format", "Certificate of origin"],
            "clearance": ["Track shipment", "Why delay?", "Expedite clearance"],
            "restricted": ["Banned items list", "License requirements", "Restricted countries"],
            "value": ["How to declare value", "Insurance cost", "Currency conversion"],
            "tracking": ["Track my shipment", "Where is my order?", "Delivery estimate"],
            "compliance": ["Compliance check", "Red flags", "Audit trail"],
            "help": ["What can you do?", "How to upload?", "Contact support"],
            "greeting": ["HS code help", "Duty calculator", "Document help"],
            "thanks": ["You're welcome!", "Any other questions?", "Rate our service"]
        }
        
        return suggestions_map.get(current_topic, ["Ask about HS codes", "Ask about duties", "Track shipment"])
    
    def get_conversation_history(self, user_email):
        """Get conversation history for a user"""
        return self.context.get(user_email, [])
    
    def clear_history(self, user_email):
        """Clear conversation history for a user"""
        if user_email in self.context:
            self.context[user_email] = []
            return True
        return False


# Global chatbot instance
chatbot = CustomsChatbot()