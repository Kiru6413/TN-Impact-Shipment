# backend/analytics_dashboard.py
import json
from datetime import datetime, timedelta
from collections import Counter
import os

# Import load_learning_history from hs_classifier
try:
    from backend.hs_classifier import load_learning_history
except ImportError:
    # Fallback function if import fails
    def load_learning_history():
        try:
            with open("backend/hs_learning_history.json", "r") as f:
                content = f.read().strip()
                if content:
                    return json.loads(content)
                return []
        except (FileNotFoundError, json.JSONDecodeError):
            return []

class AnalyticsDashboard:
    def __init__(self):
        self.shipments_file = "backend/user_shipments.json"
        self.audit_file = "backend/audit_log.json"
    
    def load_shipments(self):
        """Load all shipments"""
        try:
            with open(self.shipments_file, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
    
    def load_audit_logs(self):
        """Load audit logs"""
        try:
            with open(self.audit_file, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []
    
    def get_clearance_trends(self, months=6):
        """Get monthly clearance time trends"""
        shipments = self.load_shipments()
        audit_logs = self.load_audit_logs()
        
        # Create lookup for audit timestamps
        audit_times = {}
        for log in audit_logs:
            if log.get('action') == 'APPROVED':
                audit_times[log['shipment_id']] = log['timestamp']
        
        # Calculate clearance times
        clearance_data = []
        for email, user_shipments in shipments.items():
            for shipment in user_shipments:
                ship_id = shipment.get('shipment_id')
                upload_time = shipment.get('upload_timestamp')
                
                if ship_id in audit_times and upload_time:
                    try:
                        upload_dt = datetime.fromisoformat(upload_time)
                        audit_dt = datetime.fromisoformat(audit_times[ship_id])
                        
                        # Calculate clearance time in hours
                        hours = (audit_dt - upload_dt).total_seconds() / 3600
                        
                        clearance_data.append({
                            'date': upload_dt.strftime('%Y-%m'),
                            'hours': hours,
                            'hs_code': shipment.get('hs_code', 'Unknown'),
                            'country': shipment.get('country_of_origin', 'Unknown'),
                            'compliance': shipment.get('compliance_status', 'UNKNOWN')
                        })
                    except:
                        continue
        
        # Group by month
        months_data = {}
        for item in clearance_data:
            month = item['date']
            if month not in months_data:
                months_data[month] = []
            months_data[month].append(item['hours'])
        
        # Calculate averages
        result = []
        for month in sorted(months_data.keys())[-months:]:
            avg_hours = sum(months_data[month]) / len(months_data[month])
            result.append({
                'month': month,
                'avg_hours': round(avg_hours, 1),
                'avg_days': round(avg_hours / 24, 1),
                'count': len(months_data[month])
            })
        
        return result
    
    def get_top_hs_codes(self, limit=10):
        """Get most frequently used HS codes"""
        shipments = self.load_shipments()
        
        hs_counter = Counter()
        
        for email, user_shipments in shipments.items():
            for shipment in user_shipments:
                hs_code = shipment.get('hs_code')
                if hs_code and hs_code != 'N/A':
                    hs_counter[hs_code] += 1
        
        result = []
        for hs_code, count in hs_counter.most_common(limit):
            result.append({
                'hs_code': hs_code,
                'count': count,
                'description': self.get_hs_description(hs_code)
            })
        
        return result
    
    def get_compliance_distribution(self):
        """Get distribution of compliance statuses"""
        shipments = self.load_shipments()
        
        statuses = {'GREEN': 0, 'YELLOW': 0, 'RED': 0, 'UNKNOWN': 0}
        
        for email, user_shipments in shipments.items():
            for shipment in user_shipments:
                status = shipment.get('compliance_status', 'UNKNOWN')
                if status in statuses:
                    statuses[status] += 1
                else:
                    statuses['UNKNOWN'] += 1
        
        return [
            {'status': 'GREEN', 'count': statuses['GREEN'], 'color': '#10b981'},
            {'status': 'YELLOW', 'count': statuses['YELLOW'], 'color': '#f59e0b'},
            {'status': 'RED', 'count': statuses['RED'], 'color': '#ef4444'},
            {'status': 'UNKNOWN', 'count': statuses['UNKNOWN'], 'color': '#64748b'}
        ]
    
    def get_clearance_by_country(self):
        """Get average clearance time by country"""
        shipments = self.load_shipments()
        audit_logs = self.load_audit_logs()
        
        # Create lookup for audit timestamps
        audit_times = {}
        for log in audit_logs:
            if log.get('action') == 'APPROVED':
                audit_times[log['shipment_id']] = log['timestamp']
        
        # Group by country
        country_data = {}
        
        for email, user_shipments in shipments.items():
            for shipment in user_shipments:
                country = shipment.get('country_of_origin', 'Unknown')
                ship_id = shipment.get('shipment_id')
                upload_time = shipment.get('upload_timestamp')
                
                if ship_id in audit_times and upload_time:
                    try:
                        upload_dt = datetime.fromisoformat(upload_time)
                        audit_dt = datetime.fromisoformat(audit_times[ship_id])
                        
                        hours = (audit_dt - upload_dt).total_seconds() / 3600
                        
                        if country not in country_data:
                            country_data[country] = {'total_hours': 0, 'count': 0}
                        
                        country_data[country]['total_hours'] += hours
                        country_data[country]['count'] += 1
                    except:
                        continue
        
        result = []
        for country, data in country_data.items():
            if data['count'] > 0:
                avg_hours = data['total_hours'] / data['count']
                result.append({
                    'country': country,
                    'avg_hours': round(avg_hours, 1),
                    'avg_days': round(avg_hours / 24, 1),
                    'count': data['count']
                })
        
        # Sort by average time
        result.sort(key=lambda x: x['avg_hours'])
        return result
    
    def get_monthly_volume(self, months=6):
        """Get shipment volume by month"""
        shipments = self.load_shipments()
        
        monthly_counts = {}
        
        for email, user_shipments in shipments.items():
            for shipment in user_shipments:
                upload_time = shipment.get('upload_timestamp')
                if upload_time:
                    try:
                        month = datetime.fromisoformat(upload_time).strftime('%Y-%m')
                        if month not in monthly_counts:
                            monthly_counts[month] = 0
                        monthly_counts[month] += 1
                    except:
                        continue
        
        result = []
        for month in sorted(monthly_counts.keys())[-months:]:
            result.append({
                'month': month,
                'count': monthly_counts[month]
            })
        
        return result
    
    def get_hs_description(self, hs_code):
        """Get description for HS code"""
        try:
            with open('backend/hs_dataset.json', 'r') as f:
                hs_data = json.load(f)
            
            for item in hs_data:
                if item.get('hs_code') == hs_code:
                    return item.get('description', 'Unknown')
        except:
            pass
        
        return 'Unknown'
    
    def get_dashboard_summary(self):
        """Get complete analytics summary"""
        return {
            'clearance_trends': self.get_clearance_trends(),
            'top_hs_codes': self.get_top_hs_codes(),
            'compliance_distribution': self.get_compliance_distribution(),
            'country_clearance': self.get_clearance_by_country(),
            'monthly_volume': self.get_monthly_volume()
        }
    
    # -----------------------------------------
    # 2.1 Continuous Learning Dashboard
    # -----------------------------------------
    def get_learning_metrics(self):
        """Show how AI improves over time"""
        history = load_learning_history()
        
        if not history:
            return {
                'accuracy_trend': [],
                'total_training_samples': 0,
                'model_version': 'v2.3',
                'last_retrained': 'Never'
            }
        
        # Group by month
        monthly_accuracy = {}
        for record in history:
            month = record['timestamp'][:7]  # YYYY-MM
            if month not in monthly_accuracy:
                monthly_accuracy[month] = {'correct': 0, 'total': 0}
            
            if record.get('user_feedback') == 'approved':
                monthly_accuracy[month]['correct'] += 1
            monthly_accuracy[month]['total'] += 1
        
        # Calculate accuracy trend
        trend = []
        sorted_months = sorted(monthly_accuracy.keys())
        for month in sorted_months[-6:]:  # Last 6 months
            data = monthly_accuracy[month]
            accuracy = (data['correct'] / data['total'] * 100) if data['total'] > 0 else 0
            trend.append({
                'month': month,
                'accuracy': round(accuracy, 1),
                'samples': data['total'],
                'correct': data['correct']
            })
        
        # Get last retrained date
        last_retrained = max([r['timestamp'] for r in history]) if history else 'Never'
        if last_retrained != 'Never':
            # Format timestamp nicely
            try:
                dt = datetime.fromisoformat(last_retrained)
                last_retrained = dt.strftime('%Y-%m-%d %H:%M')
            except:
                pass
        
        # Calculate overall accuracy
        total_correct = sum([data['correct'] for data in monthly_accuracy.values()])
        total_samples = sum([data['total'] for data in monthly_accuracy.values()])
        overall_accuracy = (total_correct / total_samples * 100) if total_samples > 0 else 0
        
        return {
            'accuracy_trend': trend,
            'overall_accuracy': round(overall_accuracy, 1),
            'total_training_samples': len(history),
            'model_version': 'v2.3',
            'last_retrained': last_retrained,
            'improvement_rate': self._calculate_improvement_rate(trend)
        }
    
    def _calculate_improvement_rate(self, trend):
        """Calculate how accuracy is improving over time"""
        if len(trend) < 2:
            return 0
        
        # Compare first and last month
        first_accuracy = trend[0]['accuracy']
        last_accuracy = trend[-1]['accuracy']
        
        improvement = last_accuracy - first_accuracy
        return round(improvement, 1)