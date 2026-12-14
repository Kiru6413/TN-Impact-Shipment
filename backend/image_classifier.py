# backend/image_classifier.py
import base64
from PIL import Image
import io
import numpy as np

class ImageHSClassifier:
    def __init__(self):
        # Product categories with proper thresholds
        self.categories = {
            '8517': {  # Electronics (phones, headphones)
                'keywords': ['headphone', 'earphone', 'bluetooth', 'wireless', 'phone', 'mobile'],
                'ar_min': 1.0,
                'ar_max': 2.0,
                'description': 'Electronic device'
            },
            '8471': {  # Computers/Laptops
                'keywords': ['laptop', 'computer', 'notebook', 'keyboard'],
                'ar_min': 1.3,
                'ar_max': 2.2,
                'description': 'Computer/Laptop'
            },
            '6403': {  # Footwear
                'keywords': ['shoe', 'footwear', 'sneaker', 'boot'],
                'ar_min': 1.8,
                'ar_max': 3.0,
                'description': 'Footwear'
            },
            '6109': {  # Apparel (T-shirts)
                'keywords': ['shirt', 't-shirt', 'clothing'],
                'ar_min': 0.5,
                'ar_max': 1.2,
                'description': 'Clothing'
            },
            '3923': {  # Water bottles / Plastics
                'keywords': ['bottle', 'water', 'plastic', 'container'],
                'ar_min': 1.5,
                'ar_max': 3.5,
                'description': 'Bottle/Container'
            },
            '7013': {  # Glassware
                'keywords': ['glass', 'bottle', 'jar'],
                'ar_min': 1.5,
                'ar_max': 3.5,
                'description': 'Glass product'
            },
            '9503': {  # Toys
                'keywords': ['toy', 'doll', 'game'],
                'ar_min': 0.8,
                'ar_max': 1.8,
                'description': 'Toy'
            },
            '9018': {  # Medical
                'keywords': ['medical', 'mask', 'glove'],
                'ar_min': 0.8,
                'ar_max': 2.5,
                'description': 'Medical equipment'
            }
        }
    
    def predict_from_image(self, image_bytes, filename=""):
        """Analyze product image with REAL differentiation"""
        try:
            # Open image
            image = Image.open(io.BytesIO(image_bytes))
            
            # Get image properties
            width, height = image.size
            aspect_ratio = width / height
            
            # Analyze colors
            colors = self._get_colors(image)
            
            # Check filename for clues
            filename_lower = filename.lower() if filename else ""
            
            # SCORE SYSTEM for different products
            scores = {}
            explanations = {}
            
            for hs_code, category in self.categories.items():
                score = 0
                reasons = []
                
                # ===== 1. ASPECT RATIO CHECK (Most important) =====
                if category['ar_min'] <= aspect_ratio <= category['ar_max']:
                    score += 40
                    reasons.append(f"Shape matches {category['description']}")
                elif aspect_ratio < category['ar_min']:
                    score += 10
                    reasons.append(f"Taller than typical {category['description']}")
                elif aspect_ratio > category['ar_max']:
                    score += 10
                    reasons.append(f"Wider than typical {category['description']}")
                
                # ===== 2. COLOR ANALYSIS =====
                # Water bottles - often blue/transparent
                if hs_code in ['3923', '7013']:
                    if 'blue' in colors or 'transparent' in colors:
                        score += 30
                        reasons.append("Blue/transparent - like bottle")
                
                # Electronics - often black/gray
                if hs_code in ['8517', '8471']:
                    if 'black' in colors or 'gray' in colors or 'silver' in colors:
                        score += 25
                        reasons.append("Black/gray - electronic device")
                
                # Shoes - often white/colorful
                if hs_code == '6403':
                    if 'white' in colors or any(c in colors for c in ['red', 'blue', 'green']):
                        score += 25
                        reasons.append("Colorful - typical footwear")
                
                # T-shirts - often bright colors
                if hs_code == '6109':
                    if any(c in colors for c in ['red', 'blue', 'green', 'yellow']):
                        score += 25
                        reasons.append("Bright colors - typical clothing")
                
                # Toys - multicolor
                if hs_code == '9503':
                    if 'multicolor' in colors or len(set(colors)) > 2:
                        score += 30
                        reasons.append("Multiple colors - typical toy")
                
                # ===== 3. FILENAME CLUES =====
                for keyword in category['keywords']:
                    if keyword in filename_lower:
                        score += 30
                        reasons.append(f"Filename suggests '{keyword}'")
                        break
                
                scores[hs_code] = min(score, 99)
                explanations[hs_code] = reasons
            
            # Get best match
            if scores:
                best_hs = max(scores, key=scores.get)
                best_score = scores[best_hs]
                best_reasons = explanations[best_hs][:3]  # Top 3 reasons
                
                # Determine confidence level
                if best_score >= 70:
                    level = 'HIGH'
                    color = '#10b981'
                elif best_score >= 40:
                    level = 'MEDIUM'
                    color = '#f59e0b'
                else:
                    level = 'LOW'
                    color = '#ef4444'
                
                # Get category description
                category_desc = self.categories[best_hs]['description']
                
                return {
                    'hs_code': best_hs,
                    'confidence': best_score,
                    'level': level,
                    'color': color,
                    'method': 'image_analysis',
                    'explanation': f"📊 {category_desc}: {', '.join(best_reasons)}",
                    'details': {
                        'aspect_ratio': round(aspect_ratio, 2),
                        'dimensions': f"{width}x{height}",
                        'colors': colors[:3],
                        'all_scores': {k: v for k, v in sorted(scores.items(), key=lambda x: x[1], reverse=True)[:3]}
                    }
                }
            
            # Fallback if no scores
            return self._fallback_analysis(aspect_ratio)
            
        except Exception as e:
            print(f"Error: {e}")
            return {
                'hs_code': '9999',
                'confidence': 30,
                'level': 'LOW',
                'color': '#ef4444',
                'explanation': "Could not analyze image",
                'details': {}
            }
    
    def _get_colors(self, image):
        """Simple color detection"""
        try:
            # Resize for faster processing
            img = image.resize((50, 50))
            img_array = np.array(img)
            
            # Get average color
            avg_color = np.mean(img_array, axis=(0, 1))
            r, g, b = avg_color
            
            colors = []
            
            # Color classification
            if r > 200 and g > 200 and b > 200:
                colors.append('white')
            elif r < 50 and g < 50 and b < 50:
                colors.append('black')
            elif r > 200 and g < 100 and b < 100:
                colors.append('red')
            elif r < 100 and g > 200 and b < 100:
                colors.append('green')
            elif r < 100 and g < 100 and b > 200:
                colors.append('blue')
            elif r > 200 and g > 200 and b < 100:
                colors.append('yellow')
            elif abs(r - g) < 30 and abs(g - b) < 30 and r > 150:
                colors.append('gray')
            elif r > 150 and g < 100 and b > 150:
                colors.append('purple')
            elif r > 150 and g > 100 and b < 100:
                colors.append('orange')
            elif r > 100 and g > 50 and b < 50:
                colors.append('brown')
            
            # Check if image might be transparent (water bottle)
            if image.mode == 'RGBA':
                alpha = np.array(image)[:, :, 3]
                if np.mean(alpha) < 200:
                    colors.append('transparent')
            
            # If many colors, mark as multicolor
            if len(set(colors)) > 2:
                colors.append('multicolor')
            
            return colors if colors else ['unknown']
            
        except:
            return ['unknown']
    
    def _fallback_analysis(self, aspect_ratio):
        """Fallback based on aspect ratio only"""
        # Different products based on aspect ratio
        if aspect_ratio > 2.0:  # Very wide
            return {
                'hs_code': '6403',  # Shoes (long shape)
                'confidence': 55,
                'level': 'MEDIUM',
                'color': '#f59e0b',
                'explanation': "📐 Long/wide shape - might be footwear",
                'details': {'aspect_ratio': round(aspect_ratio, 2)}
            }
        elif aspect_ratio > 1.3:  # Moderately wide
            return {
                'hs_code': '8471',  # Laptop
                'confidence': 60,
                'level': 'MEDIUM',
                'color': '#f59e0b',
                'explanation': "📐 Wide shape - might be laptop/electronics",
                'details': {'aspect_ratio': round(aspect_ratio, 2)}
            }
        elif aspect_ratio > 0.8:  # Square-ish
            return {
                'hs_code': '8517',  # Electronics
                'confidence': 50,
                'level': 'MEDIUM',
                'color': '#f59e0b',
                'explanation': "📐 Square shape - might be electronic device",
                'details': {'aspect_ratio': round(aspect_ratio, 2)}
            }
        else:  # Tall
            return {
                'hs_code': '3923',  # Bottle
                'confidence': 65,
                'level': 'MEDIUM',
                'color': '#f59e0b',
                'explanation': "📐 Tall shape - might be bottle/container",
                'details': {'aspect_ratio': round(aspect_ratio, 2)}
            }