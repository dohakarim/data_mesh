"""
Scheduling and Task Automation for Monitoring
Runs monitoring checks on a schedule and triggers actions
"""

import schedule
import time
from datetime import datetime
from pathlib import Path
import json
import logging
from alerts import AlertManager, AlertSeverity
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class MonitoringScheduler:
    """Manages scheduled monitoring tasks"""
    
    def __init__(self, config_path: Optional[Path] = None):
        self.scheduler = schedule.Scheduler()
        self.alert_manager = AlertManager(config_path)
        self.monitoring_data = {}
        self.callbacks = {}
    
    def load_monitoring_data(self, data_path: Path) -> Dict:
        """Load current monitoring data"""
        try:
            with open(data_path, 'r') as f:
                self.monitoring_data = json.load(f)
                logger.info(f"✅ Loaded monitoring data from {data_path}")
                return self.monitoring_data
        except FileNotFoundError:
            logger.warning(f"Monitoring data file not found: {data_path}")
            return {}
    
    def save_monitoring_data(self, output_path: Path) -> None:
        """Save current monitoring state"""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'data': self.monitoring_data
            }, f, indent=2)
        logger.info(f"💾 Monitoring data saved to {output_path}")
    
    def run_monitoring_check(self) -> None:
        """Execute a full monitoring check"""
        logger.info("🔍 Running scheduled monitoring check...")
        
        try:
            alerts = self.alert_manager.run_full_check(self.monitoring_data)
            
            # Print summary
            self.alert_manager.print_alerts_summary()
            
            # Export alerts
            alerts_file = Path("platform_services/monitoring/alerts_latest.json")
            self.alert_manager.export_alerts_json(alerts_file)
            
            # Trigger callbacks for critical alerts
            critical = self.alert_manager.get_critical_alerts()
            if critical:
                self._trigger_critical_alerts(critical)
            
            # Clear for next run
            self.alert_manager.clear_alerts()
            
        except Exception as e:
            logger.error(f"❌ Monitoring check failed: {e}")
    
    def _trigger_critical_alerts(self, critical_alerts) -> None:
        """Handle critical alerts"""
        logger.warning(f"🚨 {len(critical_alerts)} critical alert(s) detected!")
        
        # Trigger registered callbacks
        if 'critical_alert' in self.callbacks:
            for callback in self.callbacks['critical_alert']:
                try:
                    callback(critical_alerts)
                except Exception as e:
                    logger.error(f"Callback failed: {e}")
    
    def register_callback(self, event: str, callback: Callable) -> None:
        """Register callback for events"""
        if event not in self.callbacks:
            self.callbacks[event] = []
        self.callbacks[event].append(callback)
        logger.info(f"📌 Registered callback for event: {event}")
    
    def schedule_hourly_check(self) -> None:
        """Schedule monitoring check every hour"""
        self.scheduler.every().hour.do(self.run_monitoring_check)
        logger.info("📅 Scheduled hourly monitoring checks")
    
    def schedule_daily_check(self, time_str: str = "09:00") -> None:
        """Schedule daily check at specific time (format: HH:MM)"""
        self.scheduler.every().day.at(time_str).do(self.run_monitoring_check)
        logger.info(f"📅 Scheduled daily monitoring check at {time_str}")
    
    def schedule_weekly_report(self, day: str = "monday", time_str: str = "09:00") -> None:
        """Schedule weekly report generation"""
        def generate_report():
            logger.info("📊 Generating weekly report...")
            self._generate_report("weekly")
        
        getattr(self.scheduler.every(), day).at(time_str).do(generate_report)
        logger.info(f"📅 Scheduled weekly report every {day} at {time_str}")
    
    def _generate_report(self, report_type: str) -> None:
        """Generate monitoring report"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'type': report_type,
            'total_alerts': len(self.alert_manager.alert_history),
            'critical_count': len([a for a in self.alert_manager.alert_history 
                                  if a.severity == AlertSeverity.CRITICAL]),
            'alerts': [a.to_dict() for a in self.alert_manager.alert_history[-50:]]  # Last 50
        }
        
        report_path = Path(f"platform_services/monitoring/report_{report_type}_{datetime.now().strftime('%Y%m%d')}.json")
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"✅ Report generated: {report_path}")
    
    def run_scheduler(self, continuous: bool = True) -> None:
        """Run the scheduler (blocking call)"""
        logger.info("🚀 Starting monitoring scheduler...")
        
        if continuous:
            while True:
                self.scheduler.run_pending()
                time.sleep(60)  # Check every minute if tasks need to run
        else:
            # Run once
            self.scheduler.run_all()
    
    def get_scheduler_status(self) -> Dict:
        """Get current scheduler status"""
        return {
            'scheduled_jobs': len(self.scheduler.jobs),
            'next_run': str(self.scheduler.idle_seconds) if self.scheduler.jobs else "No jobs scheduled",
            'jobs': [
                {
                    'job': str(job),
                    'next_run': job.next_run.isoformat() if job.next_run else None
                }
                for job in self.scheduler.jobs
            ]
        }


# Callback functions for alerts

def send_email_alert(alerts: list) -> None:
    """Send email for critical alerts"""
    logger.info(f"📧 Sending email alert for {len(alerts)} critical issue(s)")
    # Implementation would integrate with email service
    for alert in alerts:
        logger.warning(f"  - {alert}")


def post_slack_alert(alerts: list) -> None:
    """Post critical alerts to Slack"""
    logger.info(f"📱 Posting {len(alerts)} alert(s) to Slack")
    # Implementation would integrate with Slack webhook
    for alert in alerts:
        logger.warning(f"  - {alert}")


def trigger_incident_response(alerts: list) -> None:
    """Trigger incident response for critical alerts"""
    logger.warning(f"🆘 Triggering incident response for {len(alerts)} critical issue(s)")
    # Implementation would create incident tickets, notify teams, etc.


# Example usage and configuration

if __name__ == "__main__":
    import logging
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create scheduler
    scheduler = MonitoringScheduler()
    
    # Schedule monitoring checks
    scheduler.schedule_hourly_check()
    scheduler.schedule_daily_check(time_str="09:00")
    scheduler.schedule_weekly_report(day="monday", time_str="09:00")
    
    # Register alert callbacks
    scheduler.register_callback('critical_alert', send_email_alert)
    scheduler.register_callback('critical_alert', post_slack_alert)
    scheduler.register_callback('critical_alert', trigger_incident_response)
    
    # Display scheduler status
    print("📅 Scheduler Status:")
    print(json.dumps(scheduler.get_scheduler_status(), indent=2, default=str))
    
    # Note: Uncomment to run continuously (blocks execution)
    # scheduler.run_scheduler(continuous=True)
    
    print("\n✅ Monitoring scheduler configured and ready!")
    print("   To run: scheduler.run_scheduler(continuous=True)")
