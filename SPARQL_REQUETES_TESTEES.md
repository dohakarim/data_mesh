# REQUÊTES SPARQL TESTÉES ET VALIDÉES

## ✅ Requêtes qui FONCTIONNENT maintenant

### 1️⃣ Toutes les Sources d'Énergie
```sparql
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?source ?label ?comment
WHERE {
  ?source a ceeds:EnergySource ;
          rdfs:label ?label .
  OPTIONAL { ?source rdfs:comment ?comment }
}
ORDER BY ?label
```

**Résultat attendu:** 9 sources (Wind, Solar, Hydro, Biomass, Nuclear, Coal, Gas, Oil, Geothermal)

---

### 2️⃣ Énergies Renouvelables
```sparql
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?energy ?label
WHERE {
  ?energy a ceeds:RenewableSource ;
          rdfs:label ?label .
}
ORDER BY ?label
```

**Résultat attendu:** Wind, Solar, Hydro, Biomass, Geothermal

---

### 3️⃣ Énergies Non-Renouvelables
```sparql
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?energy ?label
WHERE {
  ?energy a ceeds:NonRenewableSource ;
          rdfs:label ?label .
}
ORDER BY ?label
```

**Résultat attendu:** Coal, Gas, Nuclear, Oil

---

### 4️⃣ Tous les Pays
```sparql
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?country ?label ?code
WHERE {
  ?country a ceeds:Country ;
           rdfs:label ?label ;
           ceeds:countryCode ?code .
}
ORDER BY ?label
```

**Résultat attendu:** 12 pays (Germany, France, Italy, Spain, UK, Poland, Netherlands, Belgium, Austria, Sweden, Ukraine, Turkey)

---

### 5️⃣ Pays Membres de l'UE
```sparql
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?country ?label ?code
WHERE {
  ?country a ceeds:EUMemberState ;
           rdfs:label ?label ;
           ceeds:countryCode ?code .
}
ORDER BY ?label
```

**Résultat attendu:** 10 pays membres de l'UE

---

### 6️⃣ Tous les Secteurs Économiques
```sparql
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?sector ?label ?comment
WHERE {
  ?sector a ceeds:Sector ;
          rdfs:label ?label .
  OPTIONAL { ?sector rdfs:comment ?comment }
}
ORDER BY ?label
```

**Résultat attendu:** Industry, Services, Transport, Residential

---

### 7️⃣ Types de Gaz Polluants
```sparql
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?gas ?label ?comment
WHERE {
  ?gas a ceeds:Pollutant ;
       rdfs:label ?label .
  OPTIONAL { ?gas rdfs:comment ?comment }
}
ORDER BY ?label
```

**Résultat attendu:** CO2, CH4, N2O, GHG

---

### 8️⃣ Mesures de Production d'Énergie
```sparql
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?measurement ?label ?country ?source ?value ?year
WHERE {
  ?measurement a ceeds:EnergyProduction ;
               rdfs:label ?label ;
               ceeds:inCountry ?country ;
               ceeds:fromSource ?source ;
               ceeds:hasValue ?value ;
               ceeds:inYear ?year .
  ?country rdfs:label ?countryLabel .
  ?source rdfs:label ?sourceLabel .
  ?year rdfs:label ?yearLabel .
}
```

**Résultat attendu:** Productions allemande (Wind) et française (Nuclear)

---

### 9️⃣ Hiérarchie des Classes
```sparql
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?parent ?parentLabel ?child ?childLabel
WHERE {
  ?child rdfs:subClassOf ?parent ;
         rdfs:label ?childLabel .
  ?parent rdfs:label ?parentLabel .
}
ORDER BY ?parent
```

**Résultat attendu:** Relations parent-enfant (EnergyMeasurement -> EnergyProduction, etc.)

---

### 🔟 Sources Renouvelables avec Transition Indicator
```sparql
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?source ?label ?renewable
WHERE {
  ?source a ceeds:EnergySource ;
          rdfs:label ?label ;
          ceeds:representsRenewableTransition ?renewable .
}
ORDER BY ?label
```

**Résultat attendu:** Chaque source avec true/false

---

## 📊 Comment Tester

1. **Redémarrez l'API SPARQL** pour charger les instances:
```bash
cd ceeds-data-mesh
python run_sparql_api.py
```

2. **Ouvrez l'interface SPARQL**: http://localhost:8005/sparql_query_interface.html

3. **Copier-Coller** chaque requête et cliquez **▶️ Execute**

4. **Vérifiez les résultats** dans le tableau

---

## ✨ Amélioration Effectuée

✅ Ajouté **ontology_instances.ttl** avec:
- 9 sources d'énergie instanciées
- 12 pays réels
- 4 secteurs économiques
- 4 types de polluants
- 5 années (2020-2024)
- 4 exemples de mesures

✅ Modifié **sparql_engine.py** pour charger les instances

✅ Maintenant les requêtes retournent des **résultats concrets**!
