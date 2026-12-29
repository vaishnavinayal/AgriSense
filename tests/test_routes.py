"""
AgriSense - Route Tests
Tests for Flask page routes and API endpoints.
"""
import os
import sys
import json
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


class TestRoutes(unittest.TestCase):
    """Test Flask routes and API endpoints."""

    def setUp(self):
        from app import create_app
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()

    # ── Page Routes ──────────────────────────────────────────
    def test_index_page(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

    def test_farm_page(self):
        response = self.client.get('/farm')
        self.assertEqual(response.status_code, 200)

    def test_crop_recommendation_page(self):
        response = self.client.get('/crop-recommendation')
        self.assertEqual(response.status_code, 200)

    def test_soil_analysis_page(self):
        response = self.client.get('/soil-analysis')
        self.assertEqual(response.status_code, 200)

    def test_operations_page(self):
        response = self.client.get('/operations')
        self.assertEqual(response.status_code, 200)

    def test_calendar_page(self):
        response = self.client.get('/operations/calendar')
        self.assertEqual(response.status_code, 200)

    def test_history_page(self):
        response = self.client.get('/history')
        self.assertEqual(response.status_code, 200)

    def test_ml_lab_page(self):
        response = self.client.get('/ml-lab')
        self.assertEqual(response.status_code, 200)

    def test_reports_page(self):
        response = self.client.get('/reports')
        self.assertEqual(response.status_code, 200)

    def test_about_page(self):
        response = self.client.get('/about')
        self.assertEqual(response.status_code, 200)

    # ── Prediction API ───────────────────────────────────────
    def test_predict_api_valid_input(self):
        """Test prediction with valid input."""
        response = self.client.post('/api/predict',
            data=json.dumps({
                'N': 80, 'P': 48, 'K': 40,
                'temperature': 24.5, 'humidity': 82.0,
                'ph': 6.5, 'rainfall': 230.0
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['success'])
        self.assertIn('prediction', data)
        self.assertIn('crop', data['prediction'])

    def test_predict_api_invalid_input(self):
        """Test prediction with missing input."""
        response = self.client.post('/api/predict',
            data=json.dumps({'N': 80}),
            content_type='application/json'
        )
        data = json.loads(response.data)
        self.assertFalse(data['success'])
        self.assertIn('errors', data)

    def test_predict_api_no_data(self):
        """Test prediction with no data."""
        response = self.client.post('/api/predict',
            content_type='application/json'
        )
        self.assertIn(response.status_code, [400, 500])

    def test_predict_api_negative_values(self):
        """Test prediction with negative values."""
        response = self.client.post('/api/predict',
            data=json.dumps({
                'N': -10, 'P': 48, 'K': 40,
                'temperature': 24.5, 'humidity': 82.0,
                'ph': 6.5, 'rainfall': 230.0
            }),
            content_type='application/json'
        )
        data = json.loads(response.data)
        self.assertFalse(data['success'])

    # ── Soil & Fertilizer API ────────────────────────────────
    def test_soil_analysis_api(self):
        response = self.client.post('/api/soil-analysis',
            data=json.dumps({'N': 80, 'P': 48, 'K': 40, 'ph': 6.5}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['success'])

    # ── History & Stats API ──────────────────────────────────
    def test_history_api(self):
        response = self.client.get('/api/history')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['success'])

    def test_stats_api(self):
        response = self.client.get('/api/stats')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['success'])

    # ── Field API ────────────────────────────────────────────
    def test_field_crud(self):
        """Test field create, read, update, delete."""
        # Create
        res = self.client.post('/api/fields',
            data=json.dumps({'name': 'Test Field', 'area': '2 acres', 'season': 'Kharif'}),
            content_type='application/json')
        self.assertEqual(res.status_code, 201)
        data = json.loads(res.data)
        self.assertTrue(data['success'])
        fid = data['field']['id']

        # Read
        res = self.client.get(f'/api/fields/{fid}')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(json.loads(res.data)['field']['name'], 'Test Field')

        # List
        res = self.client.get('/api/fields')
        self.assertEqual(res.status_code, 200)
        self.assertGreater(len(json.loads(res.data)['fields']), 0)

        # Update
        res = self.client.put(f'/api/fields/{fid}',
            data=json.dumps({'name': 'Updated Field'}),
            content_type='application/json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(json.loads(res.data)['field']['name'], 'Updated Field')

        # Delete
        res = self.client.delete(f'/api/fields/{fid}')
        self.assertEqual(res.status_code, 200)

    def test_field_create_requires_name(self):
        res = self.client.post('/api/fields',
            data=json.dumps({'area': '2 acres'}),
            content_type='application/json')
        self.assertEqual(res.status_code, 400)

    # ── Operation API ────────────────────────────────────────
    def test_operation_crud(self):
        """Test operation create, read, update, delete."""
        # Create
        res = self.client.post('/api/operations',
            data=json.dumps({'title': 'Test Op', 'operation_type': 'Irrigation',
                             'priority': 'High', 'planned_date': '2026-10-01'}),
            content_type='application/json')
        self.assertEqual(res.status_code, 201)
        data = json.loads(res.data)
        self.assertTrue(data['success'])
        oid = data['operation']['id']

        # List
        res = self.client.get('/api/operations')
        self.assertEqual(res.status_code, 200)

        # Update status
        res = self.client.put(f'/api/operations/{oid}',
            data=json.dumps({'status': 'In Progress'}),
            content_type='application/json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(json.loads(res.data)['operation']['status'], 'In Progress')

        # Complete
        res = self.client.put(f'/api/operations/{oid}',
            data=json.dumps({'status': 'Completed'}),
            content_type='application/json')
        self.assertEqual(res.status_code, 200)
        self.assertIsNotNone(json.loads(res.data)['operation']['completed_at'])

        # Delete
        res = self.client.delete(f'/api/operations/{oid}')
        self.assertEqual(res.status_code, 200)

    def test_operation_requires_title_and_type(self):
        res = self.client.post('/api/operations',
            data=json.dumps({'title': 'No type'}),
            content_type='application/json')
        self.assertEqual(res.status_code, 400)

    def test_operation_invalid_type_rejected(self):
        res = self.client.post('/api/operations',
            data=json.dumps({'title': 'Test', 'operation_type': 'InvalidType'}),
            content_type='application/json')
        self.assertEqual(res.status_code, 400)

    # ── Activities API ───────────────────────────────────────
    def test_activities_api(self):
        res = self.client.get('/api/activities')
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertTrue(data['success'])

    # ── Analysis saved to DB ─────────────────────────────────
    def test_analysis_saved_to_db(self):
        response = self.client.post('/api/predict',
            data=json.dumps({
                'N': 80, 'P': 48, 'K': 40,
                'temperature': 24.5, 'humidity': 82.0,
                'ph': 6.5, 'rainfall': 230.0
            }),
            content_type='application/json'
        )
        data = json.loads(response.data)
        self.assertTrue(data['success'])
        response = self.client.get('/api/history')
        history_data = json.loads(response.data)
        self.assertGreater(len(history_data['analyses']), 0)


if __name__ == '__main__':
    unittest.main()
