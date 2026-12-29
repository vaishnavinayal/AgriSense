"""
AgriSense - Phase 3 & Phase 4 Test Suite
Tests for advanced fertilizer guidance, weather intelligence (mocked),
mandi price intelligence, government schemes, location, i18n, PDF reports,
disease detection service, database extensions, and new routes/APIs.
"""
import os
import sys
import io
import json
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import config


class TestAdvancedFertilizer(unittest.TestCase):
    """Test enhanced crop-specific fertilizer guidance (rule-based)."""

    def test_crop_specific_guidance_and_ph(self):
        from services.fertilizer_service import get_fertilizer_recommendation
        res = get_fertilizer_recommendation(n=30, p=20, k=20, predicted_crop='potato', ph=5.0)
        self.assertIsNotNone(res['crop_guidance'])
        self.assertEqual(res['crop_guidance']['crop'], 'Potato')
        self.assertGreater(len(res['soil_improvements']), 0)
        self.assertGreater(len(res['precautions']), 0)
        self.assertIsNotNone(res['ph_context'])
        self.assertIn('rule-based', res['method_note'].lower())


class TestWeatherService(unittest.TestCase):
    """Test Open-Meteo integration, caching, failures, and advisories."""

    def setUp(self):
        import tempfile
        from services.weather_service import clear_cache
        clear_cache()
        self._orig_cache_dir = config.WEATHER_CACHE_DIR
        self._tmpdir = tempfile.TemporaryDirectory()
        config.WEATHER_CACHE_DIR = self._tmpdir.name

    def tearDown(self):
        config.WEATHER_CACHE_DIR = self._orig_cache_dir
        self._tmpdir.cleanup()

    def test_invalid_coordinates(self):
        from services.weather_service import get_weather
        res = get_weather('invalid', 77.0)
        self.assertIn('error', res)
        res2 = get_weather(95.0, 77.0)
        self.assertIn('error', res2)

    @patch('services.weather_service.requests.get')
    def test_weather_fetch_and_advisories(self, mock_get):
        from services.weather_service import get_weather
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {
            'timezone': 'Asia/Kolkata',
            'current': {
                'temperature_2m': 41.2,
                'relative_humidity_2m': 88,
                'precipitation': 25.0,
                'wind_speed_10m': 12.0,
                'weather_code': 65,
                'time': '2026-07-01T12:00'
            },
            'daily': {
                'time': ['2026-07-01', '2026-07-02', '2026-07-03'],
                'temperature_2m_max': [42.0, 39.0, 38.0],
                'temperature_2m_min': [28.0, 27.0, 26.0],
                'precipitation_sum': [25.0, 10.0, 10.0],
                'wind_speed_10m_max': [15.0, 12.0, 10.0],
                'weather_code': [65, 61, 61],
                'relative_humidity_2m_max': [90, 88, 86],
                'relative_humidity_2m_min': [60, 58, 55]
            }
        }
        mock_get.return_value = mock_resp

        res = get_weather(18.52, 73.85)
        self.assertNotIn('error', res)
        self.assertEqual(res['current']['temperature'], 41.2)
        self.assertEqual(len(res['forecast']), 3)
        adv_types = {a['type'] for a in res['advisories']}
        self.assertIn('high_temperature', adv_types)
        self.assertIn('heavy_rain', adv_types)
        self.assertIn('disease_risk', adv_types)

        # Second call hits memory cache
        res2 = get_weather(18.52, 73.85)
        self.assertTrue(res2.get('from_cache'))
        self.assertEqual(mock_get.call_count, 1)

    @patch('services.weather_service.requests.get')
    def test_weather_api_failure_handled_gracefully(self, mock_get):
        from services.weather_service import get_weather
        mock_get.side_effect = Exception('Network timeout')
        res = get_weather(12.34, 56.78)
        self.assertIn('error', res)
        self.assertEqual(res.get('error_type'), 'api_failure')


class TestMandiSchemesLocationsI18n(unittest.TestCase):
    """Test Mandi, Schemes, Location, and i18n services."""

    def test_mandi_prices_and_trends(self):
        from services.mandi_service import get_states, get_commodities, get_mandi_prices, get_price_trend
        states = get_states()
        commodities = get_commodities()
        self.assertGreater(len(states), 0)
        self.assertGreater(len(commodities), 0)
        res = get_mandi_prices(state=states[0], limit=10)
        self.assertTrue(res['success'])
        self.assertTrue(res['is_sample_data'])
        self.assertIn('Sample', res['data_source'])
        trend = get_price_trend(commodity=commodities[0])
        self.assertTrue(trend['success'])
        self.assertTrue(trend['is_sample_data'])

    def test_schemes_search_and_eligibility(self):
        from services.scheme_service import get_all_schemes, search_schemes, check_all_schemes_eligibility
        all_s = get_all_schemes()
        self.assertTrue(all_s['success'])
        self.assertGreaterEqual(len(all_s['schemes']), 5)
        q = search_schemes('KISAN')
        self.assertGreaterEqual(len(q['schemes']), 1)
        elig = check_all_schemes_eligibility({'is_farmer': True, 'land_holding_hectares': 1.5, 'age': 35})
        self.assertGreaterEqual(len(elig['assessments']), 5)

    def test_locations_lookup(self):
        from services.location_service import get_states, get_districts, get_location_coords
        states = get_states()
        self.assertIn('Maharashtra', states)
        dists = get_districts('Maharashtra')
        self.assertGreater(len(dists), 0)
        coords = get_location_coords('Maharashtra', dists[0])
        self.assertIsNotNone(coords)
        self.assertIn('latitude', coords)
        self.assertIn('longitude', coords)

    def test_i18n_translations(self):
        import re
        from services.i18n_service import get_translations, translate
        en = get_translations('en')
        hi = get_translations('hi')
        self.assertIn('nav', en)
        self.assertIn('nav', hi)
        self.assertNotEqual(translate('nav.dashboard', 'hi'), 'nav.dashboard')

        # Verify every data-i18n key used in any HTML template exists in both en.json and hi.json
        tmpl_dir = os.path.join(config.BASE_DIR, 'templates')
        keys_used = set()
        for fname in os.listdir(tmpl_dir):
            if fname.endswith('.html'):
                content = open(os.path.join(tmpl_dir, fname), encoding='utf-8').read()
                keys_used.update(re.findall(r'data-i18n(?:-\w+)?="([^"]+)"', content))
        self.assertGreater(len(keys_used), 60)
        for k in keys_used:
            self.assertNotEqual(translate(k, 'en'), k, f"Missing EN key: {k}")
            self.assertNotEqual(translate(k, 'hi'), k, f"Missing HI key: {k}")


class TestReportAndDiseaseServices(unittest.TestCase):
    """Test ReportLab PDF generation and Disease Detection wrapper."""

    def test_pdf_report_generation(self):
        from services.report_service import generate_pdf_report
        sample_data = {
            'input_values': {'N': 80, 'P': 48, 'K': 40, 'temperature': 24.5, 'humidity': 82, 'ph': 6.5, 'rainfall': 230},
            'prediction': {'crop': 'rice', 'confidence': 97.5, 'top_predictions': [{'crop': 'rice', 'probability': 97.5}]},
            'soil_analysis': {'overall_health': 'Good', 'nutrients': {'N': {'label': 'Nitrogen', 'value': 80, 'unit': 'kg/ha', 'status': 'Medium'}}, 'ph': {'value': 6.5, 'category': 'Neutral'}, 'recommendations': ['Maintain balance.']},
            'fertilizer_guidance': {'overall_status': 'adequate', 'summary': 'Balanced.', 'recommendations': []},
        }
        pdf_bytes = generate_pdf_report(sample_data)
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertTrue(pdf_bytes.startswith(b'%PDF-'))
        self.assertGreater(len(pdf_bytes), 1000)

    def test_minimal_pdf_fallback_generation(self):
        from services.report_service import _generate_minimal_pdf
        sample_data = {
            'input_values': {'N': 100, 'P': 20, 'K': 30},
            'prediction': {'crop': 'coffee', 'confidence': 100.0},
            'soil_analysis': {'overall_health': 'Fair', 'recommendations': ['Add Phosphorus.']},
            'fertilizer_guidance': {'overall_status': 'deficient', 'summary': 'Low P.', 'recommendations': []},
            'disease_result': {'predicted_class': 'Potato - Early Blight', 'confidence': 88.5, 'disease_info': {'description': 'Alternaria solani.'}},
            'weather': {'current': {'temperature': 27, 'humidity': 58, 'precipitation': 0}, 'advisories': []},
        }
        pdf_bytes = _generate_minimal_pdf(sample_data)
        self.assertTrue(pdf_bytes.startswith(b'%PDF-1.4'))
        self.assertTrue(pdf_bytes.endswith(b'%%EOF'))

    def test_disease_service_knowledge_lookup(self):
        from ml.disease_detection.disease_service import get_knowledge_base, _find_disease_info
        kb = get_knowledge_base()
        self.assertGreaterEqual(len(kb), 10)
        info = _find_disease_info(kb, 'Tomato_Early_Blight')
        self.assertIsNotNone(info)
        self.assertEqual(info.get('crop'), 'Tomato')

    def test_pytorch_disease_pipeline_mechanics(self):
        """Verify PyTorch transforms, stratified split, MobileNetV2 head, and forward pass without saving fake artifacts."""
        import torch
        from PIL import Image
        import tempfile
        from torchvision import datasets
        from ml.disease_detection.train_disease_model import (
            get_transforms, stratified_split, build_model
        )

        train_tf, eval_tf = get_transforms()
        with tempfile.TemporaryDirectory() as tmpdir:
            for cls_name in ['Tomato___Early_blight', 'Tomato___healthy']:
                cdir = os.path.join(tmpdir, cls_name)
                os.makedirs(cdir, exist_ok=True)
                for i in range(6):
                    Image.new('RGB', (64, 64), color=(50 + i * 10, 120, 40)).save(
                        os.path.join(cdir, f'img_{i}.jpg')
                    )

            ds = datasets.ImageFolder(tmpdir, transform=eval_tf)
            tr, va, te = stratified_split(ds, 0.70, 0.15, seed=42)
            self.assertEqual(len(tr) + len(va) + len(te), len(ds))
            self.assertGreater(len(tr), 0)

            model = build_model(num_classes=len(ds.classes), device=torch.device('cpu'), pretrained=False)
            model.eval()
            img_tensor, _ = ds[0]
            with torch.no_grad():
                out = model(img_tensor.unsqueeze(0))
            self.assertEqual(out.shape, (1, 2))


class TestPhase3Phase4Routes(unittest.TestCase):
    """Test all Phase 3 & Phase 4 Flask pages and REST API endpoints."""

    def setUp(self):
        from app import create_app
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()

    def test_new_pages_render(self):
        for path in ['/disease-detection', '/weather', '/integrated-analysis', '/mandi-prices', '/government-schemes']:
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, f"Failed page route: {path}")

    def test_mandi_endpoints(self):
        st_res = self.client.get('/api/mandi/states')
        self.assertEqual(st_res.status_code, 200)
        self.assertIn('Uttarakhand', json.loads(st_res.data)['states'])
        dist_res = self.client.get('/api/mandi/districts?state=Uttarakhand')
        self.assertEqual(dist_res.status_code, 200)
        self.assertEqual(len(json.loads(dist_res.data)['districts']), 13)
        self.assertEqual(self.client.get('/api/mandi/commodities').status_code, 200)
        res = self.client.get('/api/mandi/prices?state=Uttarakhand&district=Dehradun')
        self.assertEqual(res.status_code, 200)
        pdata = json.loads(res.data)
        self.assertTrue(pdata['is_sample_data'])
        self.assertGreater(len(pdata['prices']), 0)

    def test_schemes_endpoints(self):
        res = self.client.get('/api/schemes')
        self.assertEqual(res.status_code, 200)
        self.assertTrue(json.loads(res.data)['success'])
        res2 = self.client.post('/api/schemes/check-eligibility',
                                data=json.dumps({'is_farmer': True, 'land_holding_hectares': 1.2, 'age': 40}),
                                content_type='application/json')
        self.assertEqual(res2.status_code, 200)
        self.assertGreaterEqual(len(json.loads(res2.data)['assessments']), 5)

    def test_locations_and_translations_endpoints(self):
        self.assertEqual(self.client.get('/api/locations/states').status_code, 200)
        self.assertEqual(self.client.get('/api/locations/districts?state=Maharashtra').status_code, 200)
        res_hi = self.client.get('/api/translations/hi')
        self.assertEqual(res_hi.status_code, 200)
        self.assertEqual(json.loads(res_hi.data)['language'], 'hi')

    def test_integrated_analysis_and_pdf_report(self):
        res = self.client.post('/api/integrated-analysis',
                               data=json.dumps({'N': 80, 'P': 48, 'K': 40, 'temperature': 24.5, 'humidity': 82, 'ph': 6.5, 'rainfall': 230}),
                               content_type='application/json')
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertTrue(data['success'])
        self.assertTrue(data['modules']['crop_recommendation']['available'])
        self.assertTrue(data['modules']['soil_analysis']['available'])
        self.assertTrue(data['modules']['fertilizer_guidance']['available'])

        # Generate PDF from integrated result
        pdf_res = self.client.post('/api/report/generate',
                                   data=json.dumps(data),
                                   content_type='application/json')
        self.assertEqual(pdf_res.status_code, 200)
        self.assertEqual(pdf_res.content_type, 'application/pdf')
        self.assertTrue(pdf_res.data.startswith(b'%PDF-'))

    def test_disease_predict_rejects_missing_or_invalid_image(self):
        res_empty = self.client.post('/api/disease/predict')
        self.assertEqual(res_empty.status_code, 400)
        # Rejects invalid text upload
        res_bad = self.client.post('/api/disease/predict',
                                   data={'image': (io.BytesIO(b'not an image'), 'test.txt')},
                                   content_type='multipart/form-data')
        self.assertEqual(res_bad.status_code, 400)

    def test_disease_predict_real_leaf_image_and_ml_lab_stats(self):
        """Test live MobileNetV2 inference on a real PlantVillage leaf image and ML Lab Feature Statistics."""
        sample_dir = os.path.join(config.PLANTVILLAGE_DIR, 'Potato___Early_blight')
        if os.path.exists(sample_dir):
            imgs = [f for f in os.listdir(sample_dir) if f.lower().endswith('.jpg')]
            if imgs:
                with open(os.path.join(sample_dir, imgs[0]), 'rb') as f:
                    res = self.client.post('/api/disease/predict',
                                           data={'image': (f, imgs[0])},
                                           content_type='multipart/form-data')
                self.assertEqual(res.status_code, 200)
                data = json.loads(res.data)
                self.assertTrue(data['success'])
                self.assertIn('prediction', data)
                self.assertGreater(data['prediction']['confidence'], 0)
                self.assertIn('disease_info', data)
                # Verify real Grad-CAM explainability heatmap PNG was generated
                self.assertIn('gradcam_url', data)
                gcam_path = os.path.join(config.BASE_DIR, data['gradcam_url'].lstrip('/').replace('/', os.sep))
                self.assertTrue(os.path.exists(gcam_path))

        # Test What-If live simulation endpoint (does not increase analysis_history count)
        hist_before = len(json.loads(self.client.get('/api/history?limit=100').data)['analyses'])
        sim_res = self.client.post('/api/predict/simulate',
                                   data=json.dumps({'N': 80, 'P': 48, 'K': 40, 'temperature': 24.5, 'humidity': 82, 'ph': 6.5, 'rainfall': 230}),
                                   content_type='application/json')
        self.assertEqual(sim_res.status_code, 200)
        sim_data = json.loads(sim_res.data)
        self.assertTrue(sim_data['success'])
        self.assertIn('predicted_crop', sim_data)
        self.assertGreaterEqual(len(sim_data['top_predictions']), 1)
        hist_after = len(json.loads(self.client.get('/api/history?limit=100').data)['analyses'])
        self.assertEqual(hist_before, hist_after)

        ml_res = self.client.get('/ml-lab')
        self.assertEqual(ml_res.status_code, 200)
        html = ml_res.get_data(as_text=True)
        # Verify Feature Statistics values are actually rendered (not all dashes)
        self.assertIn('50.55', html)  # N mean in Crop_recommendation.csv
        self.assertIn('89.3%', html)  # Trained disease CNN test accuracy


if __name__ == '__main__':
    unittest.main()
