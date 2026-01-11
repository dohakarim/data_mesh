# CEEDS Data Mesh - Architecture Simplifiée

## 🎯 Vue d'ensemble

Système intégré d'analyse de transition énergétique combinant:
- **Data Mesh**: APIs de domaine (Production, Consommation, Émissions)
- **Visualisation**: Dashboard interactif Plotly
- **Sémantique RDF**: Couche ontologique avec requêtes SPARQL

---

## 📊 Partie 1: DATA MESH & VISUALISATION

### Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    BROWSER: PORT 8005                          │
│  energy_transition_dashboard.html (Plotly Dashboard)           │
│  - Production (port 8001) - Consommation (port 8002)          │
│  - Émissions (port 8003) - SPARQL (port 8004)                │
└─────────────────────────────────────────────────────────────────┘
         ↓                    ↓                  ↓                 ↓
    ┌────────┐          ┌───────────┐      ┌─────────┐       ┌─────────┐
    │ PROD   │          │ CONSUMP   │      │ EMISS   │       │ SPARQL  │
    │ :8001  │          │   :8002   │      │  :8003  │       │  :8004  │
    └────────┘          └───────────┘      └─────────┘       └─────────┘
```

### Domaines (domains/)

#### **1. Production** (`domains/production/`)
```
api/serve.py              → FastAPI endpoints
data/raw/                 → Fichiers TSV source
data/processed/           → production_data_product.csv
pipelines/transform.py    → ETL processing
contracts/                → Schema validation
```
**Endpoints:**
- `GET /health` - Vérifier le statut
- `GET /data` - Toutes les données production
- `GET /data/{country}` - Par pays

#### **2. Consommation** (`domains/consumption/`)
```
api/serve.py              → FastAPI endpoints
data/raw/                 → Fichiers TSV (industry, services, transport)
data/processed/           → consumption_data_product.csv
pipelines/transform.py    → ETL processing
```
**Endpoints:** Identique à Production

#### **3. Émissions** (`domains/emissions/`)
```
api/serve.py              → FastAPI endpoints
data/raw/                 → gas emissions by source sector.tsv
data/processed/           → emissions_data_product.csv
pipelines/transform.py    → ETL processing
```
**Endpoints:** Identique à Production

### Dashboard Principal

**Fichier:** `energy_transition_dashboard.html`

**Fonctionnalités:**
- 📈 Graphiques Plotly interactifs
- 🗺️ Filtrage par pays/année
- 🔄 Onglets Production/Consommation/Émissions
- 🔍 Bouton → SPARQL Query Interface

**Lancement:**
```bash
python run_web_server.py  # Accès: http://localhost:8005
```

---

## 🔍 Partie 2: SPARQL & RDF SÉMANTIQUE

### Architecture RDF

```
┌─────────────────────────────────────────────────────┐
│         SPARQL Query Interface (port 8005)         │
│     sparql_query_interface.html (Editor HTML)      │
└─────────────────────────────────────────────────────┘
                         ↓
              ┌──────────────────────┐
              │   SPARQL API         │
              │  sparql_api.py       │
              │  (FastAPI :8004)     │
              └──────────────────────┘
                         ↓
              ┌──────────────────────┐
              │  SPARQL Engine       │
              │  sparql_engine.py    │
              │  (rdflib)            │
              └──────────────────────┘
                    ↙            ↘
         ┌──────────────┐   ┌──────────────────┐
         │ ontology.ttl │   │ontology_instances│
         │ (158 triples)│   │  .ttl (500+ tri) │
         │              │   │                  │
         │ Schéma RDF:  │   │ Instances RDF:   │
         │ - Classes    │   │ - Pays (12)      │
         │ - Propriétés │   │ - Sources (9)    │
         │              │   │ - Mesures (38+)  │
         └──────────────┘   └──────────────────┘
```

### Fichiers RDF

#### **ontology.ttl** (Schéma - 158 triples)
Définit la structure sémantique:
```turtle
# Classes
ceeds:EnergyProduction        # Mesures de production
ceeds:EnergyConsumption       # Mesures de consommation
ceeds:GasEmission             # Mesures d'émissions
ceeds:Country                 # Pays
ceeds:EnergySource            # Sources (Wind, Solar, Nuclear...)
ceeds:Sector                  # Secteurs (Industry, Services...)

# Propriétés
ceeds:inCountry     → relie mesure à pays
ceeds:fromSource    → relie production à source
ceeds:hasValue      → valeur numérique
ceeds:hasUnit       → unité (GWH, MIO_T)
```

#### **ontology_instances.ttl** (Données - 500+ triples)
Instances concrètes (données réelles):
```turtle
# Exemple: Production éolienne Allemagne 2023
ceeds:m-de-wind-2023
  a ceeds:EnergyProduction ;
  ceeds:inCountry ceeds:country-DE ;
  ceeds:inYear ceeds:year-2023 ;
  ceeds:fromSource ceeds:source-wind ;
  ceeds:hasValue 121.5 ;
  ceeds:hasUnit "GWH" .

# Couverture: 38+ mesures couvrant tous les pays équitablement
```

### SPARQL API (`sparql_api.py`)

**FastAPI Endpoints (port 8004):**

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/query` | POST | Exécuter requête SPARQL |
| `/query/validate` | GET | Valider syntaxe SPARQL |
| `/ontology/info` | GET | Stats RDF (nombre triples, classes) |
| `/ontology/classes` | GET | Lister toutes les classes |
| `/ontology/properties` | GET | Lister toutes les propriétés |
| `/queries/predefined` | GET | Requêtes prédéfinies |

**Exemple POST /query:**
```json
{
  "query": "SELECT ?country ?value WHERE { ?m ceeds:inCountry ?c ; ceeds:hasValue ?value }"
}
```

### SPARQL Engine (`sparql_engine.py`)

Moteur de requête basé sur **rdflib**:
- Charge ontology.ttl (schéma)
- Charge ontology_instances.ttl (données)
- Exécute requêtes SPARQL
- Retourne résultats JSON

**Requête Exemple - Production par Pays:**
```sparql
PREFIX ceeds: <http://ceeds.eu/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?country ?source ?value
WHERE {
  ?measurement a ceeds:EnergyProduction ;
               ceeds:inCountry ?c ;
               ceeds:fromSource ?source ;
               ceeds:hasValue ?value .
  ?c rdfs:label ?country .
}
ORDER BY ?country
```

**Résultats:** Données équilibrées de tous les pays (Allemagne, France, Espagne, Italie, Suède, etc.)

### SPARQL Query Interface (`sparql_query_interface.html`)

**Éditeur interactif SPARQL:**
- Textarea plein écran pour requêtes
- Boutons: Execute / Validate / Clear
- 5 requêtes prédéfinies
- Affichage résultats en tableau/JSON
- Stats ontologie en temps réel

**Accès:** http://localhost:8005/sparql_query_interface.html

---

## 🚀 Lancement du Système Complet

### 1. Démarrer les 3 APIs de domaine (dans 3 terminaux)

**Terminal 1 - Production:**
```bash
cd domains/production
python -m uvicorn api.serve:app --port 8001
```

**Terminal 2 - Consommation:**
```bash
cd domains/consumption
python -m uvicorn api.serve:app --port 8002
```

**Terminal 3 - Émissions:**
```bash
cd domains/emissions
python -m uvicorn api.serve:app --port 8003
```

### 2. Démarrer SPARQL API (Terminal 4)
```bash
python run_sparql_api.py
# Écoute sur http://localhost:8004
```

### 3. Démarrer Serveur Web (Terminal 5)
```bash
python run_web_server.py
# Écoute sur http://localhost:8005
```

### 4. Accéder au système

| Service | URL | Port |
|---------|-----|------|
| 📊 Dashboard Principal | http://localhost:8005/energy_transition_dashboard.html | 8005 |
| 🔍 SPARQL Interface | http://localhost:8005/sparql_query_interface.html | 8005 |
| 📈 API Production | http://localhost:8001/docs | 8001 |
| 📉 API Consommation | http://localhost:8002/docs | 8002 |
| 💨 API Émissions | http://localhost:8003/docs | 8003 |
| ⚙️ API SPARQL | http://localhost:8004/docs | 8004 |

---

## 📋 Structure Finale Minimale

```
ceeds-data-mesh/
├── energy_transition_dashboard.html    ← Dashboard Plotly (ESSENTIEL)
├── sparql_query_interface.html         ← Éditeur SPARQL (ESSENTIEL)
├── run_sparql_api.py                   ← Lancer SPARQL API
├── run_web_server.py                   ← Lancer serveur web
├── requirements.txt                     ← Dépendances Python
│
├── domains/                             ← Data Mesh
│   ├── production/
│   │   ├── api/serve.py
│   │   ├── data/processed/production_data_product.csv
│   │   └── pipelines/transform.py
│   ├── consumption/
│   │   ├── api/serve.py
│   │   ├── data/processed/consumption_data_product.csv
│   │   └── pipelines/transform.py
│   └── emissions/
│       ├── api/serve.py
│       ├── data/processed/emissions_data_product.csv
│       └── pipelines/transform.py
│
├── platform_services/                  ← Services Sémantiques
│   ├── semantic/
│   │   ├── ontology.ttl                ← Schéma RDF (158 triples)
│   │   ├── ontology_instances.ttl      ← Données RDF (500+ triples)
│   │   ├── sparql_api.py               ← API SPARQL FastAPI
│   │   └── sparql_engine.py            ← Moteur SPARQL (rdflib)
│   └── governance/
│       ├── access_control.py
│       └── lifecycle_manager.py
│
└── ARCHITECTURE.md                      ← Ce fichier
```

---

## 🎯 Points-clés

### Data Mesh
✅ **Découplage**: Chaque domaine indépendant (production, consommation, émissions)  
✅ **APIs FastAPI**: Endpoints documentés avec Swagger  
✅ **CSV Traité**: Données transformées et validées  
✅ **Ports distincts**: 8001, 8002, 8003 = isolation des services  

### Visualisation
✅ **Plotly Interactif**: Graphiques dynamiques avec filtres  
✅ **Navigation**: Bouton vers SPARQL depuis dashboard  
✅ **Responsive**: Fonctionne sur tous les appareils  

### SPARQL & RDF
✅ **Sémantique**: 158 triples schéma + 500+ instances  
✅ **Requêtes Intelligentes**: SPARQL pour relations complexes  
✅ **Données Équilibrées**: 38+ mesures couvrant tous les pays  
✅ **Extensible**: Ajouter facilement nouveaux concepts  

---

## 📞 Support

**Problème?** Vérifiez:
1. Les 5 services tournent (ports 8001-8005)
2. `ontology_instances.ttl` contient 500+ triples
3. SPARQL API accessible: `http://localhost:8004/docs`
4. Dashboard accessible: `http://localhost:8005`

---

**Version:** 1.0  
**Dernière mise à jour:** January 2026  
**État:** ✅ Production-ready
