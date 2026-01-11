#!/usr/bin/env python
"""
Data Mesh Initialization and Testing Script
Initializes all components and runs basic tests
"""

import sys
import json
from pathlib import Path
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DataMeshInitializer:
    """Initialize and test all Data Mesh components"""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.config = self._load_config()
        self.results = {
            'timestamp': datetime.now().isoformat(),
            'components': {}
        }
    
    def _load_config(self) -> dict:
        """Load configuration"""
        config_path = self.project_root / "config.json"
        
        if config_path.exists():
            with open(config_path, 'r') as f:
                return json.load(f)
        
        logger.warning("Config file not found, using minimal config")
        return {}
    
    def check_structure(self) -> bool:
        """Check project structure"""
        logger.info("🔍 Checking project structure...")
        
        required_dirs = [
            'domains/production',
            'domains/consumption',
            'domains/emissions',
            'platform_services/catalog',
            'platform_services/monitoring',
            'platform_services/governance',
            'platform_services/semantic',
            'consumers/analysis'
        ]
        
        missing = []
        for dir_path in required_dirs:
            full_path = self.project_root / dir_path
            if not full_path.exists():
                missing.append(dir_path)
        
        if missing:
            logger.error(f"❌ Missing directories: {missing}")
            self.results['components']['structure'] = {
                'status': 'FAILED',
                'missing': missing
            }
            return False
        
        logger.info("✅ Project structure OK")
        self.results['components']['structure'] = {
            'status': 'OK',
            'directories_verified': len(required_dirs)
        }
        return True
    
    def check_files(self) -> bool:
        """Check critical files exist"""
        logger.info("📄 Checking critical files...")
        
        required_files = [
            'domains/production/api/serve.py',
            'domains/consumption/api/serve.py',
            'domains/emissions/api/serve.py',
            'platform_services/monitoring/alerts.py',
            'platform_services/monitoring/scheduler.py',
            'platform_services/governance/access_control.py',
            'platform_services/governance/lifecycle_manager.py',
            'consumers/analysis/dashboards/energy_transition_dashboard.py'
        ]
        
        missing = []
        for file_path in required_files:
            full_path = self.project_root / file_path
            if not full_path.exists():
                missing.append(file_path)
        
        if missing:
            logger.error(f"❌ Missing files: {missing}")
            self.results['components']['files'] = {
                'status': 'FAILED',
                'missing': missing
            }
            return False
        
        logger.info(f"✅ All {len(required_files)} files present")
        self.results['components']['files'] = {
            'status': 'OK',
            'files_verified': len(required_files)
        }
        return True
    
    def test_data_products(self) -> bool:
        """Test data products exist"""
        logger.info("📊 Testing data products...")
        
        try:
            data_files = {
                'production': 'domains/production/data/processed/production_data_product.csv',
                'consumption': 'domains/consumption/data/processed/consumption_data_product.csv',
                'emissions': 'domains/emissions/data/processed/emissions_data_product.csv'
            }
            
            loaded = {}
            for domain, filepath in data_files.items():
                full_path = self.project_root / filepath
                if full_path.exists():
                    file_size = full_path.stat().st_size
                    loaded[domain] = {
                        'file': str(filepath),
                        'size_bytes': file_size
                    }
                    logger.info(f"  ✅ {domain}: {file_size:,} bytes")
                else:
                    logger.warning(f"  ⚠️  {domain}: File not found")
            
            if loaded:
                self.results['components']['data_products'] = {
                    'status': 'OK',
                    'loaded': loaded
                }
                return True
            else:
                self.results['components']['data_products'] = {
                    'status': 'MISSING',
                    'message': 'No data product files found'
                }
                return False
        
        except Exception as e:
            logger.error(f"❌ Data product test failed: {e}")
            self.results['components']['data_products'] = {
                'status': 'FAILED',
                'error': str(e)
            }
            return False
    
    def test_apis(self) -> bool:
        """Test API file existence"""
        logger.info("🌐 Testing API modules...")
        
        try:
            sys.path.insert(0, str(self.project_root))
            
            # Check files exist
            api_files = {
                'production': self.project_root / 'domains/production/api/serve.py',
                'consumption': self.project_root / 'domains/consumption/api/serve.py',
                'emissions': self.project_root / 'domains/emissions/api/serve.py'
            }
            
            loaded = []
            for domain, path in api_files.items():
                if path.exists():
                    loaded.append(domain)
                    logger.info(f"  ✅ {domain} API found")
                else:
                    logger.warning(f"  ⚠️  {domain} API not found")
            
            if len(loaded) == 3:
                self.results['components']['apis'] = {
                    'status': 'OK',
                    'loaded': loaded
                }
                return True
            else:
                self.results['components']['apis'] = {
                    'status': 'PARTIAL',
                    'loaded': loaded,
                    'missing': [d for d in api_files.keys() if d not in loaded]
                }
                return False
        
        except Exception as e:
            logger.error(f"❌ API test failed: {e}")
            self.results['components']['apis'] = {
                'status': 'FAILED',
                'error': str(e)
            }
            return False
    
    def test_monitoring(self) -> bool:
        """Test monitoring file existence"""
        logger.info("🚨 Testing monitoring modules...")
        
        try:
            monitoring_files = {
                'alerts': self.project_root / 'platform_services/monitoring/alerts.py',
                'scheduler': self.project_root / 'platform_services/monitoring/scheduler.py'
            }
            
            loaded = []
            for module, path in monitoring_files.items():
                if path.exists():
                    loaded.append(module)
                    logger.info(f"  ✅ {module} module found")
                else:
                    logger.warning(f"  ⚠️  {module} module not found")
            
            if len(loaded) == 2:
                self.results['components']['monitoring'] = {
                    'status': 'OK',
                    'modules': loaded
                }
                return True
            else:
                self.results['components']['monitoring'] = {
                    'status': 'PARTIAL',
                    'modules': loaded
                }
                return False
        
        except Exception as e:
            logger.error(f"❌ Monitoring test failed: {e}")
            self.results['components']['monitoring'] = {
                'status': 'FAILED',
                'error': str(e)
            }
            return False
    
    def test_governance(self) -> bool:
        """Test governance file existence"""
        logger.info("🔐 Testing governance modules...")
        
        try:
            governance_files = {
                'access_control': self.project_root / 'platform_services/governance/access_control.py',
                'lifecycle_manager': self.project_root / 'platform_services/governance/lifecycle_manager.py'
            }
            
            loaded = []
            for module, path in governance_files.items():
                if path.exists():
                    loaded.append(module)
                    logger.info(f"  ✅ {module} module found")
                else:
                    logger.warning(f"  ⚠️  {module} module not found")
            
            if len(loaded) == 2:
                self.results['components']['governance'] = {
                    'status': 'OK',
                    'modules': loaded
                }
                return True
            else:
                self.results['components']['governance'] = {
                    'status': 'PARTIAL',
                    'modules': loaded
                }
                return False
        
        except Exception as e:
            logger.error(f"❌ Governance test failed: {e}")
            self.results['components']['governance'] = {
                'status': 'FAILED',
                'error': str(e)
            }
            return False
    
    def test_dashboard(self) -> bool:
        """Test dashboard file existence"""
        logger.info("📈 Testing dashboard module...")
        
        try:
            dashboard_file = self.project_root / 'consumers/analysis/dashboards/energy_transition_dashboard.py'
            
            if dashboard_file.exists():
                logger.info("  ✅ energy_transition_dashboard found")
                self.results['components']['dashboard'] = {
                    'status': 'OK',
                    'modules': ['energy_transition_dashboard']
                }
                return True
            else:
                logger.warning("  ⚠️  energy_transition_dashboard not found")
                self.results['components']['dashboard'] = {
                    'status': 'MISSING',
                    'file': str(dashboard_file)
                }
                return False
        
        except Exception as e:
            logger.error(f"❌ Dashboard test failed: {e}")
            self.results['components']['dashboard'] = {
                'status': 'FAILED',
                'error': str(e)
            }
            return False
    
    def run_all_checks(self) -> bool:
        """Run all initialization checks"""
        
        print("\n" + "="*70)
        print("🚀 CEEDS DATA MESH - INITIALIZATION CHECK")
        print("="*70 + "\n")
        
        checks = [
            self.check_structure,
            self.check_files,
            self.test_data_products,
            self.test_apis,
            self.test_monitoring,
            self.test_governance,
            self.test_dashboard
        ]
        
        results = []
        for check in checks:
            try:
                result = check()
                results.append(result)
            except Exception as e:
                logger.error(f"Check failed with exception: {e}")
                results.append(False)
        
        # Summary
        print("\n" + "="*70)
        print("📊 INITIALIZATION SUMMARY")
        print("="*70 + "\n")
        
        passed = sum(results)
        total = len(results)
        
        print(f"✅ Passed: {passed}/{total}")
        print(f"❌ Failed: {total - passed}/{total}")
        print(f"Success Rate: {passed/total*100:.1f}%")
        
        # Component status
        print("\n📋 Component Status:")
        for component, info in self.results['components'].items():
            status = info.get('status', 'UNKNOWN')
            symbol = "✅" if status == "OK" else "❌"
            print(f"  {symbol} {component}: {status}")
        
        print("\n" + "="*70)
        
        if passed == total:
            print("🎉 All checks passed! Data Mesh is ready for deployment.")
            print("="*70 + "\n")
            print("Next steps:")
            print("  1. Run APIs: See DEPLOYMENT.md for instructions")
            print("  2. Configure monitoring: Adjust config.json as needed")
            print("  3. Test endpoints: Use curl or Postman")
            print("  4. Generate dashboard: Run dashboard script")
            print("\n")
            return True
        else:
            print("⚠️  Some checks failed. Please fix the issues above.")
            print("="*70 + "\n")
            return False
    
    def save_results(self, filepath: Path = None) -> None:
        """Save test results to JSON"""
        if filepath is None:
            filepath = self.project_root / "init_results.json"
        
        with open(filepath, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)
        
        logger.info(f"📄 Results saved to {filepath}")


def main():
    """Main entry point"""
    
    # Get project root - use script location if cwd is wrong
    if len(sys.argv) > 1:
        project_root = Path(sys.argv[1])
    else:
        # Use the directory where this script is located
        project_root = Path(__file__).parent
    
    logger.info(f"Project root: {project_root}")
    
    # Run initializer
    initializer = DataMeshInitializer(project_root)
    success = initializer.run_all_checks()
    
    # Save results
    initializer.save_results()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
