# Model Limitations & Responsible Use Disclaimers

## 1. Crop Recommendation Model (`RandomForestClassifier`)
- Trained on 2,200 controlled benchmark records covering 22 specific crops and 7 parameters (`N`, `P`, `K`, `temperature`, `humidity`, `ph`, `rainfall`).
- Does **not** account for soil texture/salinity, micronutrients (Zn, B, Fe), local irrigation infrastructure, market demand, or variety-specific traits.
- High test accuracy (99.55%) reflects clean separation within the benchmark dataset and does not guarantee equivalent accuracy on noisy field soil-test measurements.

## 2. Crop Disease Detection Model (`MobileNetV2` CNN)
- Scope is limited strictly to **Tomato (10 classes)** and **Potato (3 classes)** present in the selected PlantVillage subset.
- PlantVillage images are primarily photographed against uniform lab backgrounds; field photos with complex backgrounds, poor lighting, multiple overlapping leaves, or nutrient/abiotic stress may produce lower confidence or misclassifications.
- Predictions below `40%` softmax probability are automatically flagged as **Uncertain Prediction**.
- **Preliminary Screening Only:** All image outputs are preliminary educational aids and must be confirmed by a qualified agronomist or plant pathologist before applying chemical fungicides/bactericides.

## 3. Rule-Based Soil & Fertilizer Guidance
- Uses general ICAR threshold categories (Low/Medium/High) rather than exact laboratory soil-test crop response (STCR) dosage equations.
- Does not replace certified laboratory soil testing for exact kg/ha fertilizer prescriptions.

## 4. Weather, Mandi Prices & Government Schemes
- **Weather:** Depends on Open-Meteo API connectivity (falls back cleanly with error messages when offline); weather advisories represent environmental risk indicators, not guaranteed disease outbreaks.
- **Mandi Prices:** Uses a clearly labeled **Sample Historical Dataset** (`mandi_prices.csv`) for offline demonstration; farmers must check `agmarknet.gov.in` or e-NAM for live auction prices.
- **Government Schemes:** Eligibility checks provide indicative rule-based screening ("Potentially Eligible" / "May Not Meet Criteria") based on snapshots verified on `2024-10-15`; final eligibility is governed exclusively by official government portals.
