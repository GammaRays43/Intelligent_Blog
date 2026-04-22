from rest_framework import status
from rest_framework.test import APITestCase

from users.models import User


class AuthAPITestCase(APITestCase):
    def test_register_and_login(self):
        register_response = self.client.post(
            "/api/auth/register/",
            {
                "username": "tester",
                "email": "tester@example.com",
                "password": "12345678",
                "first_name": "Test",
                "last_name": "User",
            },
            format="json",
        )
        self.assertEqual(register_response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username="tester").exists())
        self.assertIn("access", register_response.data["tokens"])

        login_response = self.client.post(
            "/api/auth/login/",
            {"username": "tester", "password": "12345678"},
            format="json",
        )
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        self.assertIn("refresh", login_response.data["tokens"])

# Create your tests here.
