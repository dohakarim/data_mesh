"""
SPARQL Query Engine for CEEDS Data Mesh
Allows semantic queries over RDF data
"""

from rdflib import Graph, Namespace, Literal, URIRef
from rdflib.plugins.sparql import prepareQuery
from pathlib import Path
import json
from typing import List, Dict, Any
import pandas as pd


class SPARQLEngine:
    """Execute SPARQL queries against CEEDS ontology"""
    
    def __init__(self, ontology_path: str = None):
        """
        Initialize SPARQL engine with RDF graph
        
        Args:
            ontology_path: Path to TTL ontology file
        """
        self.graph = Graph()
        
        # Load ontology
        if ontology_path is None:
            ontology_path = Path(__file__).parent / "ontology.ttl"
        
        try:
            self.graph.parse(str(ontology_path), format="turtle")
            print(f"✅ Loaded ontology: {len(self.graph)} triples")
        except Exception as e:
            print(f"⚠️ Could not load ontology: {e}")
        
        # Load instances
        instances_path = Path(__file__).parent / "ontology_instances.ttl"
        if instances_path.exists():
            try:
                self.graph.parse(str(instances_path), format="turtle")
                print(f"✅ Loaded instances: {len(self.graph)} total triples")
            except Exception as e:
                print(f"⚠️ Could not load instances: {e}")
    
    def execute_query(self, sparql_query: str) -> Dict[str, Any]:
        """
        Execute a SPARQL query and return results
        
        Args:
            sparql_query: SPARQL query string
            
        Returns:
            Dictionary with results and metadata
        """
        try:
            # Prepare and execute query
            prepared_query = prepareQuery(sparql_query, initNs={
                'ceeds': Namespace('http://ceeds.eu/ontology#'),
                'rdf': Namespace('http://www.w3.org/1999/02/22-rdf-syntax-ns#'),
                'rdfs': Namespace('http://www.w3.org/2000/01/rdf-schema#'),
                'dcat': Namespace('http://www.w3.org/ns/dcat#'),
            })
            
            results = self.graph.query(prepared_query)
            
            # Convert results to list of dicts
            result_list = []
            for row in results:
                result_dict = {}
                for var in results.vars:
                    value = row[var]
                    # Convert RDF terms to strings
                    if value is not None:
                        result_dict[str(var)] = str(value)
                    else:
                        result_dict[str(var)] = None
                result_list.append(result_dict)
            
            return {
                "status": "success",
                "count": len(result_list),
                "results": result_list,
                "columns": [str(v) for v in results.vars] if results.vars else []
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "results": [],
                "count": 0
            }
    
    def get_predefined_queries(self) -> Dict[str, str]:
        """Get dictionary of predefined SPARQL queries"""
        
        return {
            "Classes": """
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?class ?label ?comment
WHERE {
  ?class a rdfs:Class .
  ?class rdfs:label ?label .
  OPTIONAL { ?class rdfs:comment ?comment }
}
LIMIT 20
""",
            
            "Properties": """
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?property ?label ?domain ?range
WHERE {
  ?property a rdf:Property .
  ?property rdfs:label ?label .
  OPTIONAL { ?property rdfs:domain ?domain }
  OPTIONAL { ?property rdfs:range ?range }
}
LIMIT 20
""",
            
            "Energy Sources": """
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?source ?label
WHERE {
  ?source rdfs:subClassOf ceeds:EnergySource .
  ?source rdfs:label ?label .
}
""",
            
            "Measurement Types": """
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?measurement ?label ?comment
WHERE {
  ?measurement rdfs:subClassOf ceeds:EnergyMeasurement .
  ?measurement rdfs:label ?label .
  OPTIONAL { ?measurement rdfs:comment ?comment }
}
""",
            
            "Class Hierarchy": """
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?subclass ?superclass ?label
WHERE {
  ?subclass rdfs:subClassOf ?superclass .
  ?subclass rdfs:label ?label .
  FILTER(STRSTARTS(STR(?superclass), STR(ceeds:)))
}
"""
        }
    
    def validate_query(self, sparql_query: str) -> Dict[str, Any]:
        """
        Validate SPARQL query syntax
        
        Args:
            sparql_query: Query string to validate
            
        Returns:
            Validation result
        """
        try:
            prepareQuery(sparql_query, initNs={
                'ceeds': Namespace('http://ceeds.eu/ontology#'),
                'rdf': Namespace('http://www.w3.org/1999/02/22-rdf-syntax-ns#'),
            })
            return {
                "valid": True,
                "message": "Query is valid SPARQL"
            }
        except Exception as e:
            return {
                "valid": False,
                "message": str(e),
                "error": type(e).__name__
            }
    
    def get_ontology_info(self) -> Dict[str, Any]:
        """Get information about loaded ontology"""
        
        query = """
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        
        SELECT (COUNT(DISTINCT ?s) as ?subjects)
               (COUNT(DISTINCT ?p) as ?predicates)
               (COUNT(DISTINCT ?o) as ?objects)
        WHERE { ?s ?p ?o }
        """
        
        results = self.graph.query(query)
        for row in results:
            return {
                "total_triples": len(self.graph),
                "subjects": int(row[0]) if row[0] else 0,
                "predicates": int(row[1]) if row[1] else 0,
                "objects": int(row[2]) if row[2] else 0,
                "namespaces": len(list(self.graph.namespaces()))
            }
        
        return {"total_triples": len(self.graph)}


if __name__ == "__main__":
    # Test the SPARQL engine
    engine = SPARQLEngine()
    
    print("\n" + "="*70)
    print("SPARQL Query Engine - Test")
    print("="*70 + "\n")
    
    # Get predefined queries
    queries = engine.get_predefined_queries()
    print(f"📋 Available Predefined Queries: {list(queries.keys())}\n")
    
    # Get ontology info
    info = engine.get_ontology_info()
    print(f"📊 Ontology Info:")
    for key, value in info.items():
        print(f"   {key}: {value}")
    
    # Execute a sample query
    print(f"\n🔍 Executing 'Classes' query...\n")
    result = engine.execute_query(queries["Classes"])
    
    if result["status"] == "success":
        print(f"✅ Found {result['count']} results:")
        for row in result["results"][:5]:
            print(f"   {row}")
    else:
        print(f"❌ Error: {result['error']}")
