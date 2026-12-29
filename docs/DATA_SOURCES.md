# Data Sources & Attribution

| Data Source | Module | Format / Endpoint | License / Origin | Usage Notes |
|---|---|---|---|---|
| **Crop Recommendation Dataset** | Crop Recommendation (ML) | `data/raw/Crop_recommendation.csv` (2,200 rows, 22 crops) | Kaggle (Atharva Ingle) | Used to train & evaluate `crop_model.pkl` |
| **PlantVillage Leaf Image Dataset** | Disease Detection (CNN) | External download (`data/raw/plantvillage/`) | Licence not independently verified; sourced from `spMohanty/PlantVillage-Dataset` | 13 Tomato & Potato classes documented in `download_plant_dataset.py` |
| **Curated Plant Pathology Knowledge Base** | Disease Guidance | `data/raw/disease_knowledge.json` | ICAR / CABI / University extension literature | Deterministic symptoms, causes, management & prevention |
| **ICAR Nutrient & pH Thresholds** | Soil & Fertilizer | `services/soil_service.py`, `services/fertilizer_service.py` | Indian Council of Agricultural Research guidelines | Transparent rule-based N/P/K/pH interpretation & crop guidance |
| **Open-Meteo Weather API** | Weather Intelligence | `https://api.open-meteo.com/v1/forecast` | Open-Meteo (free structured weather API, no key required) | Current weather + 7-day forecast cached locally for 30 minutes |
| **Indian State & District Coordinates** | Weather & Integrated Analysis | `data/raw/indian_locations.json` | Curated district lat/lon directory (21 states) | Resolves Indian state/district selections to coordinates |
| **Sample Historical Mandi Dataset** | Mandi Price Intelligence | `data/raw/mandi_prices.csv` (800 records) | Sample demonstration dataset modeled on AGMARKNET fields | Clearly labeled **Sample Historical Data (Demo)** — never presented as live prices |
| **Government Scheme Directory** | Government Schemes | `data/raw/gov_schemes.json` (8 schemes) | Official GoI portals (`pmkisan.gov.in`, `pmfby.gov.in`, `soilhealth.dac.gov.in`, etc.) | Verified up to `2024-10-15`; includes source URLs |
| **UI Translation Dictionaries** | Multilingual (EN / HI) | `data/translations/en.json`, `hi.json` | Manually authored local dictionaries | Deterministic UI localization without external APIs |
