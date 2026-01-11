# 🚀 QUICKSTART - CEEDS Data Mesh

## ⚡ Lancer le système en 5 minutes

### Étape 1: Ouvrir 5 terminaux PowerShell dans le répertoire:
```
c:\Users\kdoha\OneDrive\Desktop\DataMesh\ceeds-data-mesh
```

---

### Étape 2: Terminal 1 - Production API (Port 8001)
```powershell
cd domains/production
python -m uvicorn api.serve:app --port 8001
```
✅ Doit afficher: `Uvicorn running on http://127.0.0.1:8001`

---

### Étape 3: Terminal 2 - Consommation API (Port 8002)
```powershell
cd domains/consumption
python -m uvicorn api.serve:app --port 8002
```
✅ Doit afficher: `Uvicorn running on http://127.0.0.1:8002`

---

### Étape 4: Terminal 3 - Émissions API (Port 8003)
```powershell
cd domains/emissions
python -m uvicorn api.serve:app --port 8003
```
✅ Doit afficher: `Uvicorn running on http://127.0.0.1:8003`

---

### Étape 5: Terminal 4 - SPARQL API (Port 8004)
```powershell
python run_sparql_api.py
```
✅ Doit afficher:
```
✅ Loaded ontology: 158 triples
✅ Loaded instances: 500+ total triples
Uvicorn running on http://127.0.0.1:8004
```

---

### Étape 6: Terminal 5 - Web Server (Port 8005)
```powershell
python run_web_server.py
```
✅ Doit afficher: `Server started on http://localhost:8005`

---

## 🎯 Accéder au Système

| Service | URL |
|---------|-----|
| **📊 Dashboard Plotly** | http://localhost:8005/energy_transition_dashboard.html |
| **🔍 SPARQL Query Interface** | http://localhost:8005/sparql_query_interface.html |
| **📚 API Production** | http://localhost:8001/docs |
| **📚 API Consommation** | http://localhost:8002/docs |
| **📚 API Émissions** | http://localhost:8003/docs |
| **⚙️ API SPARQL** | http://localhost:8004/docs |

---

## 📖 Documentation Complète

Voir [ARCHITECTURE.md](ARCHITECTURE.md) pour:
- Architecture détaillée
- Endpoins API
- Exemples SPARQL
- Structure RDF

---

## ❌ Troubleshooting

**Erreur: "Port 8001 already in use"**
```powershell
netstat -ano | findstr :8001
taskkill /PID <PID> /F
```

**Erreur: "Module not found"**
```powershell
pip install -r requirements.txt
```

**SPARQL retourne vide?**
Vérifier que `platform_services/semantic/ontology_instances.ttl` existe et contient 500+ triples

---

## ✨ Prochaines Étapes

1. ✅ Tous les serveurs tournent (5 terminaux)
2. 📊 Explorez le **Dashboard** avec les filtres
3. 🔍 Testez des **requêtes SPARQL** dans l'interface
4. 📈 Consultez les **API docs** pour d'autres appels

**Prêt à partir!** 🎉
