from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from main.models import Category, Product
from order.models import Order, OrderItem


class StoreAnalyticsTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="gadzhety", slug="gadgets")
        self.product = Product.objects.create(
            category=self.category, name="Кабель ЛР", slug="cable-lr",
            price=Decimal("500.00"), description="Тестовый кабель",
        )
        self.completed = Order.objects.create(
            user_name="Тест", phone_number="70000000000", address="Тестовый адрес",
            status="completed",
        )
        OrderItem.objects.create(order=self.completed, product=self.product,
                                 price=Decimal("500.00"), quantity=2)
        self.cancelled = Order.objects.create(
            user_name="Отмена", phone_number="70000000001", address="Тестовый адрес",
            status="cancelled",
        )
        OrderItem.objects.create(order=self.cancelled, product=self.product,
                                 price=Decimal("500.00"), quantity=3)

    def test_search_finds_category_name(self):
        response = self.client.get(reverse("main"), {"text": "Гаджеты"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Кабель ЛР")

    def test_statistics_requires_staff(self):
        response = self.client.get(reverse("statistics"))
        self.assertEqual(response.status_code, 302)

    def test_staff_statistics_excludes_cancelled_sales(self):
        user = get_user_model().objects.create_user(
            username="staff", password="test-password", is_staff=True
        )
        self.client.force_login(user)
        response = self.client.get(reverse("statistics"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["sales"]["total"], Decimal("1000"))
        self.assertEqual(list(response.context["popular"])[0]["total_sold"], 2)
