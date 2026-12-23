from django.test import TestCase
from django.urls import reverse
from .models import Category, Product


class ProductComparisonTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="gadzhety", slug="gadgets")
        self.a = Product.objects.create(category=self.category, name="Товар А", slug="a", price="100.00", description="Описание А")
        self.b = Product.objects.create(category=self.category, name="Товар Б", slug="b", price="200.00", description="Описание Б")
        self.c = Product.objects.create(category=self.category, name="Товар В", slug="c", price="300.00", description="Описание В")

    def add(self, product):
        return self.client.post(reverse("add_to_compare", args=[product.id]))

    def test_add_two_products_and_keep_after_refresh(self):
        self.add(self.a)
        self.add(self.b)
        response = self.client.get(reverse("compare_products"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Товар А")
        self.assertContains(response, "Товар Б")
        self.assertContains(response, "100.00 руб.")
        self.assertContains(response, "200.00 руб.")

    def test_duplicate_and_third_product_are_not_added(self):
        self.add(self.a)
        self.add(self.a)
        self.add(self.b)
        response = self.add(self.c)
        self.assertRedirects(response, reverse("main"))
        self.assertEqual(self.client.session["compare"], [str(self.a.id), str(self.b.id)])
        self.assertEqual(len(self.client.session["compare"]), 2)

    def test_remove_then_add_third_and_empty_state(self):
        self.add(self.a)
        self.add(self.b)
        response = self.client.post(reverse("remove_from_compare", args=[self.a.id]))
        self.assertRedirects(response, reverse("compare_products"))
        self.add(self.c)
        self.assertEqual(self.client.session["compare"], [str(self.b.id), str(self.c.id)])
        self.client.post(reverse("remove_from_compare", args=[self.b.id]))
        self.client.post(reverse("remove_from_compare", args=[self.c.id]))
        response = self.client.get(reverse("compare_products"))
        self.assertContains(response, "Пока нечего сравнивать")
        self.assertContains(response, "Перейти в каталог")
