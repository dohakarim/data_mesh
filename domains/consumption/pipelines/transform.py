"""
Energy Consumption Domain - ETL Pipeline
CEEDS Data Mesh Implementation
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Tuple, List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ConsumptionETLPipeline:
    """ETL Pipeline for Energy Consumption Data Product"""
    
    def __init__(self, domain_path: Path):
        self.domain_path = domain_path
        self.raw_path = domain_path / "data" / "raw"
        self.processed_path = domain_path / "data" / "processed"
        self.processed_path.mkdir(exist_ok=True)
        
    def extract(self, file_paths: List[str]) -> Dict[str, pd.DataFrame]:
        """Extract data from multiple TSV files (one per sector)"""
        logger.info(f"Extracting {len(file_paths)} files...")
        
        dfs = {}
        for sector, file_path in file_paths:
            logger.info(f"  Extracting {sector}: {file_path}")
            df = pd.read_csv(file_path, sep='\t', encoding='utf-8')
            dfs[sector] = df
            logger.info(f"    Loaded {len(df)} rows")
        
        return dfs
    
    def transform(self, dfs: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Transform consumption data from pivot to long format
        Handles multiple sectors: Industry, Services, Transport
        """
        logger.info("Transforming consumption data...")
        
        all_rows = []
        
        for sector, df in dfs.items():
            logger.info(f"  Processing {sector} sector...")
            
            first_col = df.columns[0]
            
            # Extract year columns
            year_cols = []
            for col in df.columns[1:]:
                try:
                    year = int(str(col).strip())
                    year_cols.append((col, year))
                except ValueError:
                    continue
            
            year_cols.sort(key=lambda x: x[1])
            
            # Transform
            for idx, row in df.iterrows():
                # Parse metadata from first column
                # Format: "freq,nrg_bal,siec,unit,country" or similar
                metadata = str(row[first_col]).strip().strip('"')
                parts = metadata.split(',')
                
                if len(parts) < 2:
                    continue
                
                country = parts[-1].strip()  # Last part is country
                freq = parts[0].strip() if len(parts) > 0 else 'A'
                siec = parts[2].strip() if len(parts) > 2 else ''
                unit = parts[3].strip() if len(parts) > 3 else 'GWH'
                
                # Validate country code
                if not country or len(country) != 2 or not country.isupper():
                    continue
                
                for col, year in year_cols:
                    value = row[col]
                    
                    if pd.isna(value) or (isinstance(value, str) and value.strip() in [':', '', 'b', 'a']):
                        continue
                    
                    try:
                        value_clean = str(value).strip().replace('b', '').replace('a', '')
                        value_float = float(value_clean)
                    except (ValueError, AttributeError):
                        continue
                    
                    all_rows.append({
                        'country': country,
                        'year': int(year),
                        'sector': sector,
                        'freq': freq,
                        'unit': unit,
                        'siec': siec,
                        'value': value_float
                    })
        
        df_long = pd.DataFrame(all_rows)
        logger.info(f"Transformed to {len(df_long)} rows (combined {len(dfs)} sectors)")
        return df_long
    
    def validate(self, df: pd.DataFrame) -> Tuple[bool, Dict]:
        """Quality checks"""
        logger.info("Validating data...")
        
        validation_results = {
            'total_rows': len(df),
            'missing_values': df['value'].isna().sum(),
            'completeness_pct': (1 - df['value'].isna().sum() / len(df)) * 100,
            'year_range': f"{df['year'].min()}-{df['year'].max()}",
            'countries': df['country'].nunique(),
            'sectors': df['sector'].nunique()
        }
        
        passed = validation_results['completeness_pct'] >= 75
        logger.info(f"Validation: {'PASSED' if passed else 'FAILED'}")
        logger.info(f"  - Completeness: {validation_results['completeness_pct']:.1f}%")
        logger.info(f"  - Sectors: {validation_results['sectors']}")
        
        return passed, validation_results
    
    def load(self, df: pd.DataFrame, filename: str):
        """Load to CSV and Parquet"""
        csv_path = self.processed_path / f"{filename}.csv"
        parquet_path = self.processed_path / f"{filename}.parquet"
        
        df.to_csv(csv_path, index=False)
        df.to_parquet(parquet_path, index=False)
        
        logger.info(f"Loaded to {csv_path}")
        logger.info(f"Loaded to {parquet_path}")
        
        return csv_path, parquet_path
    
    def run(self, input_files: List[Tuple[str, str]], output_name: str = "consumption_data_product") -> Dict:
        """Execute complete ETL pipeline"""
        logger.info("="*70)
        logger.info("CONSUMPTION DOMAIN - ETL PIPELINE")
        logger.info("="*70)
        
        try:
            # Verify all input files exist
            for sector, file_path in input_files:
                input_path = Path(file_path)
                if not input_path.exists():
                    raise FileNotFoundError(f"Input file not found for {sector}: {file_path}")
            
            # Extract
            dfs = self.extract(input_files)
            
            # Transform
            df_transformed = self.transform(dfs)
            
            # Validate
            passed, validation = self.validate(df_transformed)
            
            if not passed:
                logger.warning("Data quality issues detected")
            
            # Load
            csv_file, parquet_file = self.load(df_transformed, output_name)
            
            return {
                'status': 'success',
                'validation': validation,
                'output_files': {
                    'csv': str(csv_file),
                    'parquet': str(parquet_file)
                }
            }
            
        except Exception as e:
            logger.error(f"Pipeline failed: {e}")
            return {'status': 'failed', 'error': str(e)}


if __name__ == "__main__":
    # Example usage
    domain_path = Path(__file__).parent.parent
    pipeline = ConsumptionETLPipeline(domain_path)
    
    input_files = [
        ("Industry", str(domain_path / "data" / "raw" / "energy consumption in industry.tsv")),
        ("Services", str(domain_path / "data" / "raw" / "energy consumption in services.tsv")),
        ("Transport", str(domain_path / "data" / "raw" / "energy consumption in transport.tsv"))
    ]
    
    result = pipeline.run(input_files)
    print(f"\nPipeline Result: {result}")
