"""
Data Mesh Monitoring and Alert System
Monitors data freshness, quality metrics, and SLA compliance
"""

from datetime import datetime, timedelta
import json
from pathlib import Path
from enum import Enum
from typing import List, Dict, Optional
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AlertSeverity(Enum):
    """Alert severity levels"""
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class AlertType(Enum):
    """Types of alerts"""
    STALE_DATA = "STALE_DATA"
    QUALITY_DEGRADATION = "QUALITY_DEGRADATION"
    SLA_BREACH = "SLA_BREACH"
    AVAILABILITY_ISSUE = "AVAILABILITY_ISSUE"
    SCHEMA_MISMATCH = "SCHEMA_MISMATCH"
    DATA_ANOMALY = "DATA_ANOMALY"


class Alert:
    """Represents a single alert"""
    
    def __init__(self, 
                 alert_type: AlertType,
                 severity: AlertSeverity,
                 domain: str,
                 message: str,
                 details: Optional[Dict] = None):
        self.timestamp = datetime.now()
        self.alert_type = alert_type
        self.severity = severity
        self.domain = domain
        self.message = message
        self.details = details or {}
        self.id = f"{domain}_{alert_type.value}_{self.timestamp.timestamp()}"
    
    def to_dict(self):
        return {
            'id': self.id,
            'timestamp': self.timestamp.isoformat(),
            'type': self.alert_type.value,
            'severity': self.severity.value,
            'domain': self.domain,
            'message': self.message,
            'details': self.details
        }
    
    def __str__(self):
        return f"[{self.severity.value}] {self.alert_type.value}: {self.message}"


class AlertManager:
    """Manages monitoring and alert generation"""
    
    def __init__(self, config_path: Optional[Path] = None):
        self.config = self._load_config(config_path)
        self.alerts: List[Alert] = []
        self.alert_history: List[Alert] = []
    
    def _load_config(self, config_path: Optional[Path]) -> Dict:
        """Load configuration from file or use defaults"""
        if config_path and config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load config: {e}. Using defaults.")
        
        # Default configuration
        return {
            'freshness_threshold_days': 30,
            'min_completeness_pct': 80,
            'min_health_score': 70,
            'sla_availability_pct': 99.5,
            'alert_recipients': ['admin@datamesh.local'],
            'slack_webhook': None,
            'email_enabled': False
        }
    
    def check_data_freshness(self, data_products: List[Dict]) -> List[Alert]:
        """Check if data is stale"""
        freshness_alerts = []
        threshold_days = self.config['freshness_threshold_days']
        
        for product in data_products:
            latest_year = product.get('latest_year')
            if not latest_year:
                continue
            
            current_year = datetime.now().year
            years_old = current_year - latest_year
            days_old = years_old * 365
            
            if days_old > threshold_days:
                alert = Alert(
                    alert_type=AlertType.STALE_DATA,
                    severity=AlertSeverity.CRITICAL if days_old > threshold_days * 2 else AlertSeverity.WARNING,
                    domain=product.get('domain', 'unknown'),
                    message=f"Data {days_old} days old (threshold: {threshold_days} days)",
                    details={
                        'latest_year': latest_year,
                        'current_year': current_year,
                        'days_old': days_old,
                        'product_id': product.get('id')
                    }
                )
                freshness_alerts.append(alert)
                self.alerts.append(alert)
        
        return freshness_alerts
    
    def check_quality_metrics(self, quality_results: Dict) -> List[Alert]:
        """Check quality degradation"""
        quality_alerts = []
        min_completeness = self.config['min_completeness_pct']
        
        for domain, results in quality_results.items():
            if 'tests' not in results:
                continue
            
            completeness = results['tests'].get('completeness', {}).get('value', 100)
            schema_valid = results['tests'].get('schema', {}).get('passed', True)
            
            # Completeness check
            if completeness < min_completeness:
                alert = Alert(
                    alert_type=AlertType.QUALITY_DEGRADATION,
                    severity=AlertSeverity.CRITICAL,
                    domain=domain,
                    message=f"Completeness {completeness:.1f}% below threshold {min_completeness}%",
                    details={
                        'completeness': completeness,
                        'threshold': min_completeness,
                        'missing_pct': 100 - completeness
                    }
                )
                quality_alerts.append(alert)
                self.alerts.append(alert)
            
            # Schema validation
            if not schema_valid:
                alert = Alert(
                    alert_type=AlertType.SCHEMA_MISMATCH,
                    severity=AlertSeverity.CRITICAL,
                    domain=domain,
                    message="Schema validation failed - contract mismatch",
                    details=results['tests'].get('schema', {})
                )
                quality_alerts.append(alert)
                self.alerts.append(alert)
        
        return quality_alerts
    
    def check_health_scores(self, health_report: Dict) -> List[Alert]:
        """Check data product health scores"""
        health_alerts = []
        min_health = self.config['min_health_score']
        
        for domain, data in health_report.items():
            score = data.get('score', 100)
            
            if score < min_health:
                severity = AlertSeverity.CRITICAL if score < 50 else AlertSeverity.WARNING
                alert = Alert(
                    alert_type=AlertType.AVAILABILITY_ISSUE,
                    severity=severity,
                    domain=domain,
                    message=f"Health score {score:.0f} below threshold {min_health}",
                    details={
                        'health_score': score,
                        'threshold': min_health,
                        'status': data.get('status')
                    }
                )
                health_alerts.append(alert)
                self.alerts.append(alert)
        
        return health_alerts
    
    def check_sla_compliance(self, sla_metrics: Dict) -> List[Alert]:
        """Check SLA compliance"""
        sla_alerts = []
        min_availability = self.config['sla_availability_pct']
        
        for domain, metrics in sla_metrics.items():
            availability = metrics.get('availability_pct', 100)
            
            if availability < min_availability:
                alert = Alert(
                    alert_type=AlertType.SLA_BREACH,
                    severity=AlertSeverity.CRITICAL,
                    domain=domain,
                    message=f"SLA availability {availability:.2f}% below threshold {min_availability}%",
                    details={
                        'availability': availability,
                        'sla_threshold': min_availability,
                        'downtime_hours': metrics.get('downtime_hours', 0)
                    }
                )
                sla_alerts.append(alert)
                self.alerts.append(alert)
        
        return sla_alerts
    
    def run_full_check(self, monitoring_data: Dict) -> List[Alert]:
        """Run all monitoring checks"""
        logger.info("🔍 Starting full monitoring check...")
        
        all_alerts = []
        
        # Check freshness
        if 'data_products' in monitoring_data:
            all_alerts.extend(
                self.check_data_freshness(monitoring_data['data_products'])
            )
        
        # Check quality
        if 'quality_results' in monitoring_data:
            all_alerts.extend(
                self.check_quality_metrics(monitoring_data['quality_results'])
            )
        
        # Check health
        if 'health_report' in monitoring_data:
            all_alerts.extend(
                self.check_health_scores(monitoring_data['health_report'])
            )
        
        # Check SLA
        if 'sla_metrics' in monitoring_data:
            all_alerts.extend(
                self.check_sla_compliance(monitoring_data['sla_metrics'])
            )
        
        self.alert_history.extend(self.alerts)
        
        logger.info(f"✅ Monitoring complete. Found {len(self.alerts)} alert(s)")
        return self.alerts
    
    def get_critical_alerts(self) -> List[Alert]:
        """Get only critical alerts"""
        return [a for a in self.alerts if a.severity == AlertSeverity.CRITICAL]
    
    def export_alerts_json(self, filepath: Path) -> None:
        """Export alerts to JSON file"""
        alerts_data = {
            'timestamp': datetime.now().isoformat(),
            'total_alerts': len(self.alerts),
            'critical_count': len(self.get_critical_alerts()),
            'alerts': [a.to_dict() for a in self.alerts]
        }
        
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w') as f:
            json.dump(alerts_data, f, indent=2)
        
        logger.info(f"📄 Alerts exported to {filepath}")
    
    def print_alerts_summary(self) -> None:
        """Print alerts summary"""
        if not self.alerts:
            print("✅ No alerts - All systems healthy!")
            return
        
        print("\n" + "="*70)
        print("🚨 ALERT SUMMARY")
        print("="*70)
        
        # Group by severity
        by_severity = {}
        for alert in self.alerts:
            severity = alert.severity.value
            if severity not in by_severity:
                by_severity[severity] = []
            by_severity[severity].append(alert)
        
        # Print by severity
        for severity in ['CRITICAL', 'WARNING', 'INFO']:
            alerts_of_severity = by_severity.get(severity, [])
            if alerts_of_severity:
                print(f"\n{severity} ({len(alerts_of_severity)}):")
                for alert in alerts_of_severity:
                    print(f"  🔹 [{alert.domain}] {alert.message}")
        
        print("\n" + "="*70)
    
    def clear_alerts(self) -> None:
        """Clear current alerts (but keep history)"""
        self.alerts.clear()


# Example usage
if __name__ == "__main__":
    # Sample monitoring data
    sample_data = {
        'data_products': [
            {
                'id': 'production_data_product',
                'domain': 'production',
                'latest_year': 2023,
                'records': 1000
            },
            {
                'id': 'consumption_data_product',
                'domain': 'consumption',
                'latest_year': 2020,  # Stale!
                'records': 800
            }
        ],
        'quality_results': {
            'production': {
                'tests': {
                    'completeness': {'value': 95, 'passed': True},
                    'schema': {'passed': True}
                }
            },
            'emissions': {
                'tests': {
                    'completeness': {'value': 70, 'passed': False},  # Low!
                    'schema': {'passed': False}
                }
            }
        },
        'health_report': {
            'production': {'score': 95, 'status': '🟢 EXCELLENT'},
            'consumption': {'score': 65, 'status': '🔴 NEEDS ATTENTION'}  # Low!
        }
    }
    
    # Run monitoring
    manager = AlertManager()
    alerts = manager.run_full_check(sample_data)
    manager.print_alerts_summary()
    
    # Export alerts
    manager.export_alerts_json(Path("alerts.json"))
