from django.contrib.auth.models import User
from django.test import override_settings
from rest_framework.test import APITestCase
from rest_framework import status

from .models import Ticket


@override_settings(CACHES={
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}
})
class TicketApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="tester", password="test-pass-123"
        )

    def test_create_ticket_201(self):
        self.client.force_authenticate(self.user)
        resp = self.client.post(
            "/api/tickets",
            {"subject": "Test", "description": "x", "status": "open"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertIn("id", resp.data)

    def test_get_missing_ticket_404(self):
        resp = self.client.get("/api/tickets/999999")
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_create_without_auth_401(self):
        resp = self.client.post(
            "/api/tickets",
            {"subject": "No auth"},
            format="json",
        )
        self.assertIn(
            resp.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )