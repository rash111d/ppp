from decimal import Decimal
from django.db import transaction
from django.test import TestCase
from main.models import Category, Product
from order.models import Order, OrderItem


class TransactionRollbackTests(TestCase):
    def test_atomic_rolls_back_on_error(self):
        category = Category.objects.create(name="clothes", slug="test-clothes")
        product = Product.objects.create(
            category=category,
            name="Test Hoodie",
            slug="test-hoodie",
            price=Decimal("100.00"),
            available=True,
        )

        initial_orders_count = Order.objects.count()
        initial_items_count = OrderItem.objects.count()

        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                order = Order.objects.create(
                    user_name="Тест Пользователь",
                    phone_number="+77000000000",
                    address="Алматы, ул. Тестовая, 1",
                    status="new",
                )
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    price=product.price,
                    quantity=2,
                )
                raise RuntimeError("Искусственная ошибка для проверки отката транзакции")

        self.assertEqual(Order.objects.count(), initial_orders_count)
        self.assertEqual(OrderItem.objects.count(), initial_items_count)
        self.assertFalse(Order.objects.filter(user_name="Тест Пользователь").exists())