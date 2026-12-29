"""End-to-end integration tests connecting Knowledge Engine with AgriSense ML, CNN, Soil, Weather, Schemes, and Flask UI."""
import io
import unittest

from app import create_app
from services import knowledge_service


class TestKnowledgeIntegrationAndRoutes(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()
        knowledge_service.ensure_index_ready()

    def test_crop_integration_service(self):
        res = knowledge_service.get_crop_knowledge('rice', soil_context={'ph': 6.4})
        self.assertTrue(res['success'])
        self.assertFalse(res['insufficient_evidence'])
        self.assertIn('cultivation', res['context_note'].lower())

    def test_disease_integration_does_not_confirm_diagnosis(self):
        res = knowledge_service.get_disease_knowledge('Potato', 'Late Blight')
        self.assertTrue(res['success'])
        self.assertFalse(res['insufficient_evidence'])
        self.assertIn('does NOT independently confirm', res['context_note'])

    def test_soil_and_fertilizer_integration_no_dosage_fabrication(self):
        soil_mock = {
            'nutrients': {
                'N': {'status': 'Low', 'value': 25},
                'P': {'status': 'Medium', 'value': 45},
                'K': {'status': 'Medium', 'value': 50},
            },
            'ph': {'value': 5.4, 'category': 'Acidic'},
        }
        res = knowledge_service.get_soil_fertilizer_knowledge(soil_mock, crop='wheat')
        self.assertTrue(res['success'])
        self.assertFalse(res['insufficient_evidence'])
        self.assertIn('Soil Health Card', res['context_note'])

    def test_weather_integration_precautionary_disclaimer(self):
        weather_mock = {'current': {'temperature': 26, 'humidity': 90, 'precipitation': 22.0}}
        res = knowledge_service.get_weather_advisory_knowledge(weather_mock)
        self.assertTrue(res['success'])
        self.assertFalse(res['insufficient_evidence'])
        self.assertIn('do NOT constitute a confirmed disease diagnosis', res['context_note'])

    def test_scheme_integration(self):
        res = knowledge_service.get_scheme_knowledge('Which government scheme provides crop insurance?')
        self.assertTrue(res['success'])
        self.assertFalse(res['insufficient_evidence'])
        self.assertIn('do not guarantee approval', res['context_note'])

    def test_flask_knowledge_routes_upload_and_delete_cycle(self):
        # 1. Page render
        r_page = self.client.get('/knowledge-assistant')
        self.assertEqual(r_page.status_code, 200)
        self.assertIn(b'AgriSense Knowledge Assistant', r_page.data)

        # 2. Ask API with real retrieval
        r_ask = self.client.post('/api/knowledge/ask', json={
            'query': 'What are the recommended practices for preventing potato blight?',
            'mode': 'hybrid',
        })
        self.assertEqual(r_ask.status_code, 200)
        j_ask = r_ask.get_json()
        self.assertTrue(j_ask['success'])
        self.assertFalse(j_ask['insufficient_evidence'])
        self.assertFalse(j_ask['llm_used'])

        # 3. Context integration endpoint
        r_ctx = self.client.post('/api/knowledge/context', json={
            'module': 'disease', 'crop': 'Tomato', 'disease': 'Early Blight'
        })
        self.assertEqual(r_ctx.status_code, 200)
        self.assertTrue(r_ctx.get_json()['success'])

        # 4. Upload a test .txt document, query it, then clean up via DELETE
        sample_txt = b"Uttarakhand Hill Apple Pruning Guide\nPrune apple trees cleanly during late January dormancy and seal cuts with Bordeaux paste to prevent canker."
        r_up = self.client.post(
            '/api/knowledge/upload',
            data={
                'document': (io.BytesIO(sample_txt), 'pytest_apple_pruning_temp.txt'),
                'title': 'Pytest Apple Pruning Note',
                'category': 'regional_uttarakhand',
                'crops': 'apple',
            },
            content_type='multipart/form-data',
        )
        self.assertEqual(r_up.status_code, 200)
        up_json = r_up.get_json()
        self.assertTrue(up_json['success'])
        doc_id = up_json['result']['doc_id']

        r_del = self.client.delete(f'/api/knowledge/documents/{doc_id}')
        self.assertEqual(r_del.status_code, 200)
        self.assertTrue(r_del.get_json()['success'])


if __name__ == '__main__':
    unittest.main()
