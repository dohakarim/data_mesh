"""
Gas Emissions Domain - ETL Pipeline
CEEDS Data Mesh Implementation
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EmissionsETLPipeline:
    """ETL Pipeline for Gas Emissions Data Product"""
    
    def __init__(self, domain_path: Path):
        self.domain_path = domain_path
        self.raw_path = domain_path / "data" / "raw"
        self.processed_path = domain_path / "data" / "processed"
        self.processed_path.mkdir(exist_ok=True)
        
    def extract(self, file_path: str) -> pd.DataFrame:
        """Extract emissions data from TSV file"""
        logger.info(f"Extracting: {file_path}")
        df = pd.read_csv(file_path, sep='\t', encoding='utf-8')
        logger.info(f"Loaded {len(df)} rows, {len(df.columns)} columns")
        return df
    
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform emissions data from pivot to long format
        Handles CRF classifications and multiple pollutants
        """
        logger.info("Transforming emissions data...")
        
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
        logger.info(f"Found {len(year_cols)} years: {year_cols[0][1]}-{year_cols[-1][1]}")
        
        # Transform
        result_rows = []
        for idx, row in df.iterrows():
            # Parse metadata from first column
            # Format: "freq,airpol,src_crf,unit,country" or similar
            metadata = str(row[first_col]).strip().strip('"')
            parts = metadata.split(',')
            
            if len(parts) < 2:
                continue
            
            country = parts[-1].strip()  # Last part is country
            freq = parts[0].strip() if len(parts) > 0 else 'A'
            airpol = parts[1].strip() if len(parts) > 1 else ''  # Second part is pollutant
            unit = parts[3].strip() if len(parts) > 3 else 'MIO_T'
            src_crf = parts[2].strip() if len(parts) > 2 else ''
            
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
                
                result_rows.append({
                    'country': country,
                    'year': int(year),
                    'freq': freq,
                    'unit': unit,
                    'airpol': airpol,
                    'src_crf': src_crf,
                    'value': value_float
                })
        
        df_long = pd.DataFrame(result_rows)
        logger.info(f"Transformed to {len(df_long)} rows (long format)")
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
            'pollutants': df['airpol'].nunique(),
            'sectors': df['src_crf'].nunique()
        }
        
        passed = validation_results['completeness_pct'] >= 85
        logger.info(f"Validation: {'PASSED' if passed else 'FAILED'}")
        logger.info(f"  - Completeness: {validation_results['completeness_pct']:.1f}%")
        logger.info(f"  - Pollutants: {validation_results['pollutants']}")
        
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
    
    def run(self, input_file: str, output_name: str = "emissions_data_product") -> Dict:
        """Execute complete ETL pipeline"""
        logger.info("="*70)
        logger.info("EMISSIONS DOMAIN - ETL PIPELINE")
        logger.info("="*70)
        
        try:
            # Verify input file exists
            input_path = Path(input_file)
            if not input_path.exists():
                raise FileNotFoundError(f"Input file not found: {input_file}")
            
            # Extract
            df_raw = self.extract(input_file)
            
            # Transform
            df_transformed = self.transform(df_raw)
            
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
    pipeline = EmissionsETLPipeline(domain_path)
    
    raw_file = domain_path / "data" / "raw" / "gas emissions by source sector.tsv"
    result = pipeline.run(str(raw_file))
    
    print(f"\nPipeline Result: {result}")
