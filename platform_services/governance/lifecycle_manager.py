"""
Data Retention and Lifecycle Management Policy
Manages data retention rules and compliance policies
"""

from enum import Enum
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
import json
import logging

logger = logging.getLogger(__name__)


class RetentionPolicy(Enum):
    """Data retention policy types"""
    PERMANENT = "permanent"          # Keep indefinitely
    LONG_TERM = "long_term"          # Keep 7+ years
    STANDARD = "standard"            # Keep 3-5 years
    SHORT_TERM = "short_term"        # Keep 1-2 years
    TEMPORARY = "temporary"          # Keep 30-90 days


class DataCategory(Enum):
    """Categories of data"""
    RAW_DATA = "raw_data"
    PROCESSED_DATA = "processed_data"
    CACHE = "cache"
    LOGS = "logs"
    BACKUPS = "backups"


class LifecycleManager:
    """Manages data lifecycle and retention policies"""
    
    def __init__(self, config_path: Optional[Path] = None):
        self.policies = self._initialize_policies(config_path)
        self.data_inventory: Dict[str, Dict] = {}
    
    def _initialize_policies(self, config_path: Optional[Path]) -> Dict:
        """Initialize retention policies"""
        
        if config_path and config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load policies: {e}. Using defaults.")
        
        # Default retention policies (in years)
        return {
            DataCategory.RAW_DATA.value: {
                RetentionPolicy.PERMANENT.value: 999,      # Forever
                RetentionPolicy.LONG_TERM.value: 7,
                RetentionPolicy.STANDARD.value: 5,
                RetentionPolicy.SHORT_TERM.value: 2,
                RetentionPolicy.TEMPORARY.value: 0.25     # 3 months
            },
            DataCategory.PROCESSED_DATA.value: {
                RetentionPolicy.PERMANENT.value: 999,
                RetentionPolicy.LONG_TERM.value: 7,
                RetentionPolicy.STANDARD.value: 5,
                RetentionPolicy.SHORT_TERM.value: 2,
                RetentionPolicy.TEMPORARY.value: 0.25
            },
            DataCategory.CACHE.value: {
                RetentionPolicy.PERMANENT.value: 2,
                RetentionPolicy.LONG_TERM.value: 1,
                RetentionPolicy.STANDARD.value: 0.5,      # 6 months
                RetentionPolicy.SHORT_TERM.value: 0.25,   # 3 months
                RetentionPolicy.TEMPORARY.value: 0.08     # 30 days
            },
            DataCategory.LOGS.value: {
                RetentionPolicy.PERMANENT.value: 7,
                RetentionPolicy.LONG_TERM.value: 3,
                RetentionPolicy.STANDARD.value: 1,
                RetentionPolicy.SHORT_TERM.value: 90/365,  # 90 days
                RetentionPolicy.TEMPORARY.value: 30/365    # 30 days
            },
            DataCategory.BACKUPS.value: {
                RetentionPolicy.PERMANENT.value: 7,
                RetentionPolicy.LONG_TERM.value: 5,
                RetentionPolicy.STANDARD.value: 3,
                RetentionPolicy.SHORT_TERM.value: 1,
                RetentionPolicy.TEMPORARY.value: 0.25
            }
        }
    
    def register_dataset(self, 
                         dataset_id: str,
                         category: DataCategory,
                         retention_policy: RetentionPolicy,
                         created_date: Optional[datetime] = None,
                         size_bytes: int = 0) -> None:
        """Register a dataset with retention policy"""
        
        if created_date is None:
            created_date = datetime.now()
        
        self.data_inventory[dataset_id] = {
            'dataset_id': dataset_id,
            'category': category.value,
            'retention_policy': retention_policy.value,
            'created_date': created_date.isoformat(),
            'size_bytes': size_bytes,
            'last_accessed': datetime.now().isoformat(),
            'deletion_date': self._calculate_deletion_date(category, retention_policy, created_date)
        }
        
        logger.info(f"✅ Dataset registered: {dataset_id} ({retention_policy.value})")
    
    def _calculate_deletion_date(self, 
                                  category: DataCategory,
                                  policy: RetentionPolicy,
                                  created_date: datetime) -> str:
        """Calculate when data should be deleted"""
        
        retention_years = self.policies[category.value][policy.value]
        deletion_date = created_date + timedelta(days=365 * retention_years)
        
        return deletion_date.isoformat()
    
    def get_datasets_for_deletion(self) -> List[Dict]:
        """Get datasets that have exceeded retention period"""
        
        now = datetime.now()
        datasets_to_delete = []
        
        for dataset_id, info in self.data_inventory.items():
            deletion_date = datetime.fromisoformat(info['deletion_date'])
            
            if now >= deletion_date:
                datasets_to_delete.append(info)
        
        return datasets_to_delete
    
    def get_expiring_datasets(self, days_warning: int = 30) -> List[Dict]:
        """Get datasets expiring within warning period"""
        
        now = datetime.now()
        warning_date = now + timedelta(days=days_warning)
        expiring = []
        
        for dataset_id, info in self.data_inventory.items():
            deletion_date = datetime.fromisoformat(info['deletion_date'])
            
            if now < deletion_date <= warning_date:
                days_until_deletion = (deletion_date - now).days
                info['days_until_deletion'] = days_until_deletion
                expiring.append(info)
        
        return expiring
    
    def extend_retention(self, dataset_id: str, additional_years: int) -> bool:
        """Extend retention period for a dataset"""
        
        if dataset_id not in self.data_inventory:
            logger.warning(f"Dataset not found: {dataset_id}")
            return False
        
        current_deletion = datetime.fromisoformat(self.data_inventory[dataset_id]['deletion_date'])
        new_deletion = current_deletion + timedelta(days=365 * additional_years)
        
        self.data_inventory[dataset_id]['deletion_date'] = new_deletion.isoformat()
        
        logger.info(f"✅ Retention extended for {dataset_id}: new deletion date {new_deletion.date()}")
        return True
    
    def mark_as_accessed(self, dataset_id: str) -> None:
        """Update last access timestamp"""
        
        if dataset_id in self.data_inventory:
            self.data_inventory[dataset_id]['last_accessed'] = datetime.now().isoformat()
    
    def get_retention_status(self, dataset_id: str) -> Dict:
        """Get retention status for a dataset"""
        
        if dataset_id not in self.data_inventory:
            return {}
        
        info = self.data_inventory[dataset_id]
        deletion_date = datetime.fromisoformat(info['deletion_date'])
        now = datetime.now()
        
        return {
            'dataset_id': dataset_id,
            'created_date': info['created_date'],
            'deletion_date': info['deletion_date'],
            'days_until_deletion': (deletion_date - now).days,
            'retention_policy': info['retention_policy'],
            'size_mb': info['size_bytes'] / (1024*1024),
            'status': 'EXPIRED' if now > deletion_date else 'ACTIVE'
        }
    
    def get_compliance_metrics(self) -> Dict:
        """Get compliance metrics"""
        
        now = datetime.now()
        total_datasets = len(self.data_inventory)
        total_size_bytes = sum(d['size_bytes'] for d in self.data_inventory.values())
        
        expired = len([d for d in self.data_inventory.values() 
                      if datetime.fromisoformat(d['deletion_date']) < now])
        
        expiring_30days = len(self.get_expiring_datasets(days_warning=30))
        
        by_category = {}
        for category in DataCategory:
            count = sum(1 for d in self.data_inventory.values() 
                       if d['category'] == category.value)
            by_category[category.value] = count
        
        by_policy = {}
        for policy in RetentionPolicy:
            count = sum(1 for d in self.data_inventory.values() 
                       if d['retention_policy'] == policy.value)
            by_policy[policy.value] = count
        
        return {
            'total_datasets': total_datasets,
            'total_size_mb': total_size_bytes / (1024*1024),
            'expired_datasets': expired,
            'expiring_in_30_days': expiring_30days,
            'by_category': by_category,
            'by_retention_policy': by_policy,
            'compliance_score': (1 - expired/total_datasets) * 100 if total_datasets > 0 else 100
        }
    
    def export_inventory(self, filepath: Path) -> None:
        """Export inventory to JSON"""
        
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        inventory_data = {
            'timestamp': datetime.now().isoformat(),
            'total_datasets': len(self.data_inventory),
            'datasets': list(self.data_inventory.values()),
            'compliance_metrics': self.get_compliance_metrics()
        }
        
        with open(filepath, 'w') as f:
            json.dump(inventory_data, f, indent=2, default=str)
        
        logger.info(f"📄 Inventory exported to {filepath}")
    
    def print_inventory_summary(self) -> None:
        """Print inventory summary"""
        
        print("\n" + "="*70)
        print("📦 DATA LIFECYCLE INVENTORY")
        print("="*70)
        
        metrics = self.get_compliance_metrics()
        
        print(f"\n📊 Overview:")
        print(f"  Total Datasets: {metrics['total_datasets']}")
        print(f"  Total Size: {metrics['total_size_mb']:,.0f} MB")
        print(f"  Expired: {metrics['expired_datasets']}")
        print(f"  Expiring (30 days): {metrics['expiring_in_30_days']}")
        print(f"  Compliance Score: {metrics['compliance_score']:.1f}%")
        
        print(f"\n📁 By Category:")
        for category, count in metrics['by_category'].items():
            print(f"  {category}: {count}")
        
        print(f"\n⏰ By Retention Policy:")
        for policy, count in metrics['by_retention_policy'].items():
            print(f"  {policy}: {count}")
        
        # Show expiring datasets
        expiring = self.get_expiring_datasets(days_warning=30)
        if expiring:
            print(f"\n⚠️  Expiring in 30 days ({len(expiring)}):")
            for dataset in expiring[:5]:
                print(f"   {dataset['dataset_id']}: {dataset['days_until_deletion']} days left")
        
        print("\n" + "="*70)


if __name__ == "__main__":
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Initialize manager
    manager = LifecycleManager()
    
    # Register sample datasets
    datasets = [
        ("prod_raw_2023", DataCategory.RAW_DATA, RetentionPolicy.LONG_TERM, 1000000000),
        ("prod_processed_2023", DataCategory.PROCESSED_DATA, RetentionPolicy.STANDARD, 500000000),
        ("cache_temp", DataCategory.CACHE, RetentionPolicy.TEMPORARY, 100000000),
        ("logs_2023", DataCategory.LOGS, RetentionPolicy.SHORT_TERM, 50000000),
        ("backup_prod", DataCategory.BACKUPS, RetentionPolicy.LONG_TERM, 2000000000),
    ]
    
    for dataset_id, category, policy, size in datasets:
        manager.register_dataset(dataset_id, category, policy, size_bytes=size)
    
    # Print summary
    manager.print_inventory_summary()
    
    # Export inventory
    manager.export_inventory(Path("data_inventory.json"))
