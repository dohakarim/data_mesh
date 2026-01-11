"""
Data Governance and Access Control System
Implements role-based access control (RBAC) and audit logging
"""

from enum import Enum
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Set
import json
import logging
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)


class Role(Enum):
    """User roles in the Data Mesh"""
    ADMIN = "admin"
    DOMAIN_OWNER = "domain_owner"
    DATA_ENGINEER = "data_engineer"
    DATA_ANALYST = "data_analyst"
    BUSINESS_USER = "business_user"
    CONSUMER = "consumer"


class Action(Enum):
    """Allowed actions on data"""
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    PUBLISH = "publish"
    VALIDATE = "validate"
    MONITOR = "monitor"
    AUDIT = "audit"


class DataClassification(Enum):
    """Data sensitivity classification"""
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


@dataclass
class User:
    """Represents a user in the system"""
    user_id: str
    email: str
    role: Role
    domain: Optional[str] = None  # For domain owners
    active: bool = True
    created_at: str = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()


@dataclass
class Resource:
    """Represents a data resource"""
    resource_id: str
    name: str
    domain: str
    classification: DataClassification
    owner: str  # user_id
    created_at: str = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()


@dataclass
class AccessLog:
    """Audit log entry"""
    timestamp: str
    user_id: str
    resource_id: str
    action: str
    allowed: bool
    reason: Optional[str] = None


class AccessControlManager:
    """Manages data access control and permissions"""
    
    def __init__(self):
        self.users: Dict[str, User] = {}
        self.resources: Dict[str, Resource] = {}
        self.access_logs: List[AccessLog] = []
        self.access_matrix: Dict[Role, Set[Action]] = self._initialize_access_matrix()
    
    def _initialize_access_matrix(self) -> Dict[Role, Set[Action]]:
        """Define access matrix: Role -> Allowed Actions"""
        return {
            Role.ADMIN: {
                Action.READ, Action.WRITE, Action.DELETE, 
                Action.PUBLISH, Action.VALIDATE, Action.MONITOR, Action.AUDIT
            },
            Role.DOMAIN_OWNER: {
                Action.READ, Action.WRITE, Action.DELETE,
                Action.PUBLISH, Action.VALIDATE, Action.MONITOR
            },
            Role.DATA_ENGINEER: {
                Action.READ, Action.WRITE, Action.VALIDATE, Action.MONITOR
            },
            Role.DATA_ANALYST: {
                Action.READ, Action.VALIDATE
            },
            Role.BUSINESS_USER: {
                Action.READ
            },
            Role.CONSUMER: {
                Action.READ
            }
        }
    
    def register_user(self, user: User) -> bool:
        """Register a new user"""
        if user.user_id in self.users:
            logger.warning(f"User {user.user_id} already registered")
            return False
        
        self.users[user.user_id] = user
        logger.info(f"✅ User registered: {user.user_id} ({user.role.value})")
        return True
    
    def register_resource(self, resource: Resource) -> bool:
        """Register a data resource"""
        if resource.resource_id in self.resources:
            logger.warning(f"Resource {resource.resource_id} already registered")
            return False
        
        self.resources[resource.resource_id] = resource
        logger.info(f"✅ Resource registered: {resource.resource_id} ({resource.classification.value})")
        return True
    
    def check_access(self, 
                     user_id: str, 
                     resource_id: str, 
                     action: Action) -> bool:
        """Check if user can perform action on resource"""
        
        # Validate user and resource exist
        if user_id not in self.users:
            self._log_access(user_id, resource_id, action, False, "User not found")
            return False
        
        if resource_id not in self.resources:
            self._log_access(user_id, resource_id, action, False, "Resource not found")
            return False
        
        user = self.users[user_id]
        resource = self.resources[resource_id]
        
        # Check if user is active
        if not user.active:
            self._log_access(user_id, resource_id, action, False, "User inactive")
            return False
        
        # Check if action is allowed for role
        allowed_actions = self.access_matrix.get(user.role, set())
        if action not in allowed_actions:
            reason = f"Action {action.value} not allowed for role {user.role.value}"
            self._log_access(user_id, resource_id, action, False, reason)
            return False
        
        # Check resource classification vs user level
        access_allowed = self._check_classification_access(user, resource)
        
        if access_allowed:
            self._log_access(user_id, resource_id, action, True)
        else:
            reason = f"Insufficient clearance for {resource.classification.value} resource"
            self._log_access(user_id, resource_id, action, False, reason)
        
        return access_allowed
    
    def _check_classification_access(self, user: User, resource: Resource) -> bool:
        """Check if user has clearance for resource classification"""
        
        # Admin can access everything
        if user.role == Role.ADMIN:
            return True
        
        # Domain owner can access own domain
        if user.role == Role.DOMAIN_OWNER:
            return resource.domain == user.domain or resource.classification == DataClassification.PUBLIC
        
        # Based on classification level
        classification_access = {
            DataClassification.PUBLIC: {
                Role.ADMIN, Role.DOMAIN_OWNER, Role.DATA_ENGINEER, 
                Role.DATA_ANALYST, Role.BUSINESS_USER, Role.CONSUMER
            },
            DataClassification.INTERNAL: {
                Role.ADMIN, Role.DOMAIN_OWNER, Role.DATA_ENGINEER, Role.DATA_ANALYST
            },
            DataClassification.CONFIDENTIAL: {
                Role.ADMIN, Role.DOMAIN_OWNER, Role.DATA_ENGINEER
            },
            DataClassification.RESTRICTED: {
                Role.ADMIN, Role.DOMAIN_OWNER
            }
        }
        
        allowed_roles = classification_access.get(resource.classification, set())
        return user.role in allowed_roles
    
    def _log_access(self, user_id: str, resource_id: str, action: Action, 
                    allowed: bool, reason: Optional[str] = None) -> None:
        """Log access attempt"""
        log_entry = AccessLog(
            timestamp=datetime.now().isoformat(),
            user_id=user_id,
            resource_id=resource_id,
            action=action.value,
            allowed=allowed,
            reason=reason
        )
        self.access_logs.append(log_entry)
    
    def get_user_permissions(self, user_id: str) -> Dict:
        """Get all permissions for a user"""
        if user_id not in self.users:
            return {}
        
        user = self.users[user_id]
        allowed_actions = self.access_matrix.get(user.role, set())
        
        # Get accessible resources
        accessible_resources = [
            r.resource_id for r in self.resources.values()
            if self._check_classification_access(user, r)
        ]
        
        return {
            'user_id': user_id,
            'role': user.role.value,
            'allowed_actions': [a.value for a in allowed_actions],
            'accessible_resources': accessible_resources
        }
    
    def revoke_access(self, user_id: str) -> bool:
        """Revoke user access by deactivating"""
        if user_id not in self.users:
            return False
        
        self.users[user_id].active = False
        logger.info(f"⛔ Access revoked for user: {user_id}")
        return True
    
    def get_audit_log(self, 
                      user_id: Optional[str] = None,
                      resource_id: Optional[str] = None,
                      start_date: Optional[str] = None,
                      end_date: Optional[str] = None) -> List[Dict]:
        """Get filtered audit logs"""
        
        filtered_logs = self.access_logs
        
        if user_id:
            filtered_logs = [l for l in filtered_logs if l.user_id == user_id]
        
        if resource_id:
            filtered_logs = [l for l in filtered_logs if l.resource_id == resource_id]
        
        if start_date:
            filtered_logs = [l for l in filtered_logs if l.timestamp >= start_date]
        
        if end_date:
            filtered_logs = [l for l in filtered_logs if l.timestamp <= end_date]
        
        return [asdict(log) for log in filtered_logs]
    
    def get_compliance_report(self, 
                             start_date: Optional[str] = None,
                             end_date: Optional[str] = None) -> Dict:
        """Generate compliance and audit report"""
        
        logs = self.get_audit_log(start_date=start_date, end_date=end_date)
        
        denied_accesses = [l for l in logs if not l['allowed']]
        
        report = {
            'period_start': start_date or logs[0]['timestamp'] if logs else None,
            'period_end': end_date or logs[-1]['timestamp'] if logs else None,
            'total_access_attempts': len(logs),
            'allowed_accesses': len(logs) - len(denied_accesses),
            'denied_accesses': len(denied_accesses),
            'denial_rate_pct': (len(denied_accesses) / len(logs) * 100) if logs else 0,
            'top_denied_reasons': self._get_top_denied_reasons(denied_accesses),
            'active_users': sum(1 for u in self.users.values() if u.active),
            'total_registered_resources': len(self.resources)
        }
        
        return report
    
    def _get_top_denied_reasons(self, denied_accesses: List[Dict], top_n: int = 5) -> Dict:
        """Get top reasons for access denial"""
        reasons = {}
        for log in denied_accesses:
            reason = log.get('reason', 'Unknown')
            reasons[reason] = reasons.get(reason, 0) + 1
        
        return dict(sorted(reasons.items(), key=lambda x: x[1], reverse=True)[:top_n])
    
    def export_audit_log(self, filepath: Path) -> None:
        """Export audit log to JSON"""
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        logs_data = {
            'timestamp': datetime.now().isoformat(),
            'total_entries': len(self.access_logs),
            'logs': [asdict(log) for log in self.access_logs]
        }
        
        with open(filepath, 'w') as f:
            json.dump(logs_data, f, indent=2, default=str)
        
        logger.info(f"📄 Audit log exported to {filepath}")
    
    def print_audit_summary(self) -> None:
        """Print audit summary"""
        print("\n" + "="*70)
        print("📋 AUDIT SUMMARY")
        print("="*70)
        
        print(f"\n👥 Users:")
        print(f"  Active: {sum(1 for u in self.users.values() if u.active)}")
        print(f"  Inactive: {sum(1 for u in self.users.values() if not u.active)}")
        
        print(f"\n📦 Resources:")
        print(f"  Total: {len(self.resources)}")
        for classification in DataClassification:
            count = sum(1 for r in self.resources.values() if r.classification == classification)
            print(f"  {classification.value.capitalize()}: {count}")
        
        print(f"\n📊 Access Logs:")
        denied = sum(1 for log in self.access_logs if not log.allowed)
        total = len(self.access_logs)
        print(f"  Total attempts: {total}")
        print(f"  Allowed: {total - denied}")
        print(f"  Denied: {denied}")
        if total > 0:
            print(f"  Denial rate: {denied/total*100:.1f}%")
        
        print("\n" + "="*70)


# Example usage

if __name__ == "__main__":
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Initialize system
    acm = AccessControlManager()
    
    # Register users
    admin = User("admin1", "admin@datamesh.local", Role.ADMIN)
    owner = User("owner1", "owner@production.local", Role.DOMAIN_OWNER, domain="production")
    engineer = User("engineer1", "engineer@datamesh.local", Role.DATA_ENGINEER)
    analyst = User("analyst1", "analyst@company.com", Role.DATA_ANALYST)
    
    for user in [admin, owner, engineer, analyst]:
        acm.register_user(user)
    
    # Register resources
    prod_public = Resource(
        "prod_data_public",
        "Production Data (Public)",
        "production",
        DataClassification.PUBLIC,
        "owner1"
    )
    
    prod_confidential = Resource(
        "prod_data_confidential",
        "Production Data (Confidential)",
        "production",
        DataClassification.CONFIDENTIAL,
        "owner1"
    )
    
    for resource in [prod_public, prod_confidential]:
        acm.register_resource(resource)
    
    # Test access control
    print("\n🔐 Testing Access Control:")
    print("-" * 70)
    
    test_cases = [
        ("admin1", "prod_data_confidential", Action.READ),
        ("analyst1", "prod_data_confidential", Action.READ),
        ("analyst1", "prod_data_public", Action.READ),
        ("engineer1", "prod_data_confidential", Action.WRITE),
    ]
    
    for user_id, resource_id, action in test_cases:
        allowed = acm.check_access(user_id, resource_id, action)
        status = "✅ ALLOWED" if allowed else "❌ DENIED"
        print(f"{status}: {user_id} -> {resource_id} ({action.value})")
    
    # Print summary
    acm.print_audit_summary()
    
    # Print compliance report
    print("\n📊 COMPLIANCE REPORT:")
    print("-" * 70)
    report = acm.get_compliance_report()
    for key, value in report.items():
        print(f"  {key}: {value}")
