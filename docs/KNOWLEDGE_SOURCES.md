# AgriSense Knowledge Sources & Provenance Policy

## 1. Provenance Integrity Rules
- Every indexed document records `doc_id`, `title`, `organization`, `publication_date`, `document_name`, `source_url`, `source_type`, `license_info`, and domain tags (`crops`, `diseases`, `regions`).
- **Clear Source Distinction:** Retrieved results distinguish:
  1. `international_guideline` — Agricultural publications from FAO.
  2. `official_government` — Portal summaries citing official Government of India schemes.
  3. `agrisense_curated_reference` — Technical guides authored inside AgriSense using project datasets and established agronomic principles.
  4. `user_uploaded` — Local agricultural PDFs/text files uploaded via the administrator interface.

## 2. Public GitHub Knowledge Corpus

The public repository includes six knowledge documents in `data/knowledge_base/raw/`. These are listed in `data/knowledge_base/metadata/documents_manifest.json`.

| Doc ID | Title | Organization | Type | Pages | Chunks |
|---|---|---|---|---:|---:|
| `agrisense_tomato_potato_diseases` | Tomato and Potato Disease Identification and Management Reference Guide | AgriSense Curated Technical Reference | `agrisense_curated_reference` | 4 | 4 |
| `agrisense_soil_nutrient_management` | Soil Health, pH Correction, and Integrated Nutrient Management Reference | AgriSense Curated Technical Reference | `agrisense_curated_reference` | 4 | 4 |
| `agrisense_irrigation_weather_precautions` | Irrigation Practices, Field Drainage, and Weather Risk Precautions Guide | AgriSense Curated Technical Reference | `agrisense_curated_reference` | 3 | 3 |
| `agrisense_crop_cultivation_guide` | Crop Cultivation and Agro-Climatic Suitability Guide | AgriSense Curated Technical Reference | `agrisense_curated_reference` | 2 | 3 |
| `agrisense_indian_gov_schemes` | Indian Government Agricultural Schemes & Farmer Welfare Compendium | Official Portal Summaries | `official_government` | 3 | 3 |
| `agrisense_uttarakhand_sustainable_farming` | Uttarakhand Regional Agriculture & Sustainable Hill-to-Plains Farming Guide | AgriSense Curated Technical Reference | `agrisense_curated_reference` | 2 | 2 |
| **Public Corpus Total** | **6 Documents** | **Curated + Government Portal Summaries** | — | **18** | **19** |

## 3. Additional Local-Only FAO Sources

The following two FAO publications are retained in the local development environment but are not distributed through the public GitHub repository. Their entries are maintained in the ignored local manifest `documents_manifest.local.json`.

| Doc ID | Title | Organization | Source |
|---|---|---|---|
| `fao_save_grow_cereals` | *Save and Grow in Practice: Maize, Rice, Wheat — A Guide to Sustainable Cereal Production* | Food and Agriculture Organization (FAO), 2016 | https://www.fao.org/3/a-i4009e.pdf |
| `fao_optimizing_soil_moisture` | *Optimizing Soil Moisture for Plant Production (FAO Soils Bulletin)* | Food and Agriculture Organization (FAO) | https://www.fao.org/3/y4690e/y4690e.pdf |

These documents can be indexed locally when their source files are available. Check the applicable source terms before redistributing them.

## 4. Adding Additional ICAR / KVK / State PDFs

Local administrators can upload agricultural PDFs directly via the **Knowledge Base & Upload** tab in `/knowledge-assistant`, or add entries to the appropriate manifest and run:

```bash
python -m knowledge_engine.build_index
```
