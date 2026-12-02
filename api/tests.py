from django.test import TestCase
from rest_framework.test import APIClient

from .models import Product


class ProductApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_crud_products(self):
        res = self.client.post("/api/products/", {"nombre": "Mouse", "precio": "25.50", "stock": 10, "categoria": "electronica"}, format="json")
        self.assertEqual(res.status_code, 201)
        pid = res.data["id"]
        self.assertEqual(self.client.get("/api/products/").data["count"], 1)
        res = self.client.patch(f"/api/products/{pid}/", {"stock": 3}, format="json")
        self.assertEqual(res.data["stock"], 3)
        self.assertEqual(self.client.delete(f"/api/products/{pid}/").status_code, 204)
        self.assertFalse(Product.objects.exists())

    def test_rejects_negative_price(self):
        res = self.client.post("/api/products/", {"nombre": "X1", "precio": "-1", "stock": 1}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_health_ok(self):
        res = self.client.get("/health/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["database"]["status"], "up")
