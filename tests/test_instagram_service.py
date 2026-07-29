import unittest
from unittest.mock import patch, MagicMock

from models.instagram_profile import InstagramProfileModel
from services.instagram_stats_service import InstagramStatsService
from controllers.instagram_controller import InstagramController


class TestInstagramStatsService(unittest.TestCase):

    def test_model_normalization(self):
        """Prueba que el modelo mapee correctamente screenName, name y usersCount."""
        raw_response = {
            "data": {
                "screenName": "nuala.vzla",
                "name": "Nuala Venezuela",
                "usersCount": 15400
            }
        }
        model = InstagramProfileModel.from_api_response(raw_response)
        self.assertEqual(model.screen_name, "nuala.vzla")
        self.assertEqual(model.name, "Nuala Venezuela")
        self.assertEqual(model.followers_count, 15400)

    @patch("requests.get")
    def test_fetch_profile_stats_success(self, mock_get):
        """Prueba la respuesta exitosa (200 OK) del servicio con requests."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "screenName": "nuala.vzla",
                "name": "Nuala Venezuela",
                "usersCount": 15400
            }
        }
        mock_get.return_value = mock_response

        service = InstagramStatsService(api_key="fake_test_key")
        profile = service.fetch_profile_stats("https://www.instagram.com/nuala.vzla/")

        self.assertEqual(profile.screen_name, "nuala.vzla")
        self.assertEqual(profile.name, "Nuala Venezuela")
        self.assertEqual(profile.followers_count, 15400)

    @patch("requests.get")
    def test_auth_error_403(self, mock_get):
        """Prueba que se lance InstagramAuthError ante un error 403."""
        mock_response = MagicMock()
        mock_response.status_code = 403
        mock_response.text = "Forbidden / Unauthorized API Key"
        mock_get.return_value = mock_response

        service = InstagramStatsService(api_key="invalid_key")
        controller = InstagramController(service)
        success, result = controller.get_profile_info("https://www.instagram.com/test/")

        self.assertFalse(success)
        self.assertIn("InstagramAuthError", result)

    @patch("requests.get")
    def test_not_found_error_404(self, mock_get):
        """Prueba que se lance InstagramNotFoundError ante un error 404."""
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.text = "Not Found"
        mock_get.return_value = mock_response

        service = InstagramStatsService(api_key="test_key")
        controller = InstagramController(service)
        success, result = controller.get_profile_info("https://www.instagram.com/nonexistent/")

        self.assertFalse(success)
        self.assertIn("InstagramNotFoundError", result)


if __name__ == "__main__":
    unittest.main()
