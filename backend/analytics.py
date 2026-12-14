import json
import os
import numpy as np
from datetime import datetime, timedelta
import random

class DutyPredictor:
    def __init__(self):
        self.historical_data = self.load_historical_data()
        self.country_rates = self.load_country_rates()
    
    def load_historical_data(self):
        """Load historical duty payments"""
        try:
            with open('backend/historical_duties.json', 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            data = self.generate_sample_data()
            # Save sample data for future use
            os.makedirs('backend', exist_ok=True)
            with open('backend/historical_duties.json', 'w') as f:
                json.dump(data, f, indent=2)
            return data
    
    def generate_sample_data(self):
        """Generate sample historical data for demo"""
        data = []
        countries = ["USA", "China", "Germany", "India", "UK", "Japan"]
        hs_codes = ["8517", "8471", "8504", "8544", "8473", "8528"]
        
        for _ in range(100):
            data.append({
                "hs_code": random.choice(hs_codes),
                "country": random.choice(countries),
                "value": random.randint(1000, 50000),
                "duty_paid": random.randint(50, 5000),
                "duty_rate": round(random.uniform(0.05, 0.25), 3),
                "timestamp": (datetime.now() - timedelta(days=random.randint(1, 365))).isoformat()
            })
        
        return data
    
    def load_country_rates(self):
        """Load base duty rates by country and HS code"""
        return {
            "USA": {
                "8517": 0.035,  # 3.5%
                "8471": 0.0,    # 0% (ITA)
                "8504": 0.027,  # 2.7%
                "default": 0.05  # 5%
            },
            "China": {
                "8517": 0.08,
                "8471": 0.0,
                "8504": 0.12,
                "default": 0.1
            },
            "India": {
                "8517": 0.15,
                "8471": 0.1,
                "8504": 0.18,
                "default": 0.12
            },
            "Germany": {
                "8517": 0.02,
                "8471": 0.0,
                "8504": 0.027,
                "default": 0.03
            }
        }
    
    def estimate_duty(self, hs_code, country, value, quantity=1):
        """Estimate duty using historical patterns"""
        total_value = float(value) * int(quantity)
        
        # Get base rate
        country_rates = self.country_rates.get(country, self.country_rates.get("USA"))
        base_rate = country_rates.get(hs_code, country_rates.get("default", 0.05))
        
        # Adjust based on historical patterns
        historical_avg = self.get_historical_average(hs_code, country)
        if historical_avg:
            # Blend base rate with historical (70% historical, 30% base)
            final_rate = (0.7 * historical_avg) + (0.3 * base_rate)
        else:
            final_rate = base_rate
        
        # Calculate estimated duty
        estimated_duty = total_value * final_rate
        
        # Calculate confidence interval
        historical_variance = self.get_historical_variance(hs_code, country)
        if historical_variance:
            confidence_interval = estimated_duty * historical_variance
        else:
            confidence_interval = estimated_duty * 0.2  # 20% variance if no history
        
        return {
            "hs_code": hs_code,
            "country": country,
            "declared_value": total_value,
            "estimated_duty_rate": round(final_rate * 100, 2),
            "estimated_duty": round(estimated_duty, 2),
            "confidence_interval": {
                "min": round(estimated_duty - confidence_interval, 2),
                "max": round(estimated_duty + confidence_interval, 2)
            },
            "confidence_level": "High" if historical_avg else "Medium",
            "factors": self.get_duty_factors(hs_code, country)
        }
    
    def get_historical_average(self, hs_code, country):
        """Get average historical duty rate for this combination"""
        relevant = [d for d in self.historical_data 
                   if d["hs_code"] == hs_code and d["country"] == country]
        
        if len(relevant) < 3:
            return None
        
        rates = [d["duty_rate"] for d in relevant]
        return sum(rates) / len(rates)
    
    def get_historical_variance(self, hs_code, country):
        """Get variance in historical rates"""
        relevant = [d for d in self.historical_data 
                   if d["hs_code"] == hs_code and d["country"] == country]
        
        if len(relevant) < 5:
            return 0.15  # Default 15% variance
        
        rates = [d["duty_rate"] for d in relevant]
        mean = sum(rates) / len(rates)
        variance = sum((r - mean) ** 2 for r in rates) / len(rates)
        return min(0.3, variance / mean)  # Cap at 30%
    
    def get_duty_factors(self, hs_code, country):
        """Get factors affecting duty rate"""
        factors = []
        
        # Trade agreements
        agreements = {
            "USA": ["USMCA", "WTO"],
            "Germany": ["EU", "WTO"],
            "India": ["SAFTA", "WTO"],
            "China": ["RCEP", "WTO"]
        }
        
        if country in agreements:
            factors.append(f"Trade agreements: {', '.join(agreements[country])}")
        
        # Product-specific
        if hs_code.startswith("85"):
            factors.append("Electronics - may qualify for ITA zero-duty")
        elif hs_code.startswith("84"):
            factors.append("Machinery - standard MFN rates apply")
        
        # Add seasonal factors
        current_month = datetime.now().month
        if current_month in [11, 12]:
            factors.append("Peak season - potential for expedited fees")
        
        return factors
    
    def predict_clearance_time(self, hs_code, country, compliance_status):
        """Predict customs clearance time based on history"""
        base_times = {
            "USA": 2,
            "Germany": 1,
            "India": 4,
            "China": 3,
            "default": 3
        }
        
        base_time = base_times.get(country, base_times["default"])
        
        # Adjust based on compliance
        if compliance_status == "GREEN":
            multiplier = 0.8
        elif compliance_status == "YELLOW":
            multiplier = 1.5
        else:  # RED
            multiplier = 3.0
        
        # HS code complexity
        if hs_code.startswith("85"):  # Electronics often faster
            multiplier *= 0.9
        
        predicted_days = base_time * multiplier
        
        return {
            "predicted_days": round(predicted_days, 1),
            "min_days": round(predicted_days * 0.7, 1),
            "max_days": round(predicted_days * 1.3, 1),
            "confidence": "High" if compliance_status == "GREEN" else "Medium"
        }
    
    # -----------------------------------------
    # Enhance analytics.py - Duty Trend Forecasting
    # -----------------------------------------
    def forecast_duty_trends(self, hs_code, country, months=6):
        """Predict future duty rates based on trends"""
        historical = [d for d in self.historical_data 
                      if d['hs_code'] == hs_code and d['country'] == country]
        
        if len(historical) < 3:
            return {
                "error": "Insufficient historical data",
                "message": f"Need at least 3 records, found {len(historical)}",
                "forecast": []
            }
        
        # Sort by timestamp
        historical.sort(key=lambda x: x['timestamp'])
        
        # Get recent rates (last 10 entries or all if less)
        recent_data = historical[-10:] if len(historical) > 10 else historical
        rates = [d['duty_rate'] for d in recent_data]
        timestamps = [d['timestamp'] for d in recent_data]
        
        # Simple linear trend analysis
        if len(rates) >= 2:
            # Calculate trend coefficient
            x = list(range(len(rates)))
            z = np.polyfit(x, rates, 1) if len(rates) > 1 else [0, rates[0]]
            slope = z[0] if len(z) > 0 else 0
            intercept = z[1] if len(z) > 1 else rates[0]
            
            # Normalize trend to monthly change
            trend = slope
        else:
            trend = 0
            intercept = rates[0] if rates else 0.1
        
        # Generate forecast
        forecast = []
        current_rate = rates[-1] if rates else 0.1
        
        for i in range(1, months + 1):
            predicted_rate = current_rate + (trend * i)
            # Ensure rate stays within reasonable bounds (0% to 35%)
            predicted_rate = max(0.0, min(0.35, predicted_rate))
            
            # Calculate confidence level (decreases over time)
            if i <= 2:
                confidence = "High"
            elif i <= 4:
                confidence = "Medium"
            else:
                confidence = "Low"
            
            forecast.append({
                'month': (datetime.now() + timedelta(days=30*i)).strftime('%Y-%m'),
                'predicted_rate': round(predicted_rate, 3),
                'predicted_rate_percent': f"{round(predicted_rate * 100, 1)}%",
                'confidence': confidence,
                'trend_direction': "increasing" if trend > 0.001 else ("decreasing" if trend < -0.001 else "stable")
            })
        
        # Calculate volatility
        if len(rates) > 1:
            volatility = np.std(rates) / np.mean(rates) if np.mean(rates) > 0 else 0
        else:
            volatility = 0.1
        
        return {
            'hs_code': hs_code,
            'country': country,
            'forecast': forecast,
            'summary': {
                'current_rate': round(current_rate * 100, 1),
                'trend': round(trend * 100, 2),
                'volatility': round(volatility * 100, 1),
                'data_points': len(rates),
                'forecast_months': months
            },
            'historical_rates': [
                {
                    'date': timestamps[i][:10] if i < len(timestamps) else None,
                    'rate': round(rates[i] * 100, 1)
                }
                for i in range(len(rates))
            ][-5:]  # Last 5 historical rates
        }
    
    def get_trend_analysis(self, hs_code=None, country=None):
        """Get overall trend analysis across all data"""
        filtered_data = self.historical_data
        
        if hs_code:
            filtered_data = [d for d in filtered_data if d['hs_code'] == hs_code]
        if country:
            filtered_data = [d for d in filtered_data if d['country'] == country]
        
        if len(filtered_data) < 5:
            return {
                "error": "Insufficient data for trend analysis",
                "message": f"Need at least 5 records, found {len(filtered_data)}"
            }
        
        # Group by month
        monthly_rates = {}
        for record in filtered_data:
            month = record['timestamp'][:7]  # YYYY-MM
            if month not in monthly_rates:
                monthly_rates[month] = []
            monthly_rates[month].append(record['duty_rate'])
        
        # Calculate monthly averages
        months = sorted(monthly_rates.keys())
        avg_rates = [sum(monthly_rates[m]) / len(monthly_rates[m]) for m in months]
        
        # Calculate trend
        if len(avg_rates) >= 2:
            x = list(range(len(avg_rates)))
            z = np.polyfit(x, avg_rates, 1)
            trend = z[0]
        else:
            trend = 0
        
        # Identify seasonal patterns
        seasonal_factors = {}
        for month in months:
            m = month[5:7]  # MM
            if m not in seasonal_factors:
                seasonal_factors[m] = []
            seasonal_factors[m].extend(monthly_rates[month])
        
        seasonality = {}
        for month, rates in seasonal_factors.items():
            if rates:
                seasonality[month] = sum(rates) / len(rates)
        
        return {
            'overall_trend': round(trend * 100, 2),
            'trend_direction': "increasing" if trend > 0.001 else ("decreasing" if trend < -0.001 else "stable"),
            'months_analyzed': len(months),
            'total_records': len(filtered_data),
            'seasonality': seasonality,
            'monthly_averages': [
                {
                    'month': months[i],
                    'avg_rate': round(avg_rates[i] * 100, 1)
                }
                for i in range(len(months))
            ][-12:]  # Last 12 months
        }