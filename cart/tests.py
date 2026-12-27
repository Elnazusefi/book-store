from django.test import TestCase
from django.urls import reverse

from catalog.models import Edition

from .models import Cart, CartItem


class CartUpdateTests(TestCase):
    fixtures = ["demo_data.json"]

    def setUp(self):
        self.edition = Edition.objects.filter(stock__gte=3).first()
        self.client.get(reverse("cart:detail"))
        self.cart = Cart.objects.get(session_key=self.client.session.session_key)
        self.item = CartItem.objects.create(cart=self.cart, edition=self.edition, quantity=1)

    def test_cart_page_uses_auto_update_and_accessible_delete_icon(self):
        response = self.client.get(reverse("cart:detail"))

        self.assertContains(response, "data-cart-quantity-form")
        self.assertContains(response, "data-cart-item-total")
        self.assertContains(response, "aria-label=\"حذف ")
        self.assertNotContains(response, ">به‌روزرسانی</button>")

    def test_ajax_update_returns_recalculated_totals(self):
        response = self.client.post(
            reverse("cart:update", args=[self.item.id]),
            {"quantity": 3},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 200)
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, 3)
        self.assertEqual(response.json()["quantity"], 3)
        self.assertEqual(response.json()["item_total"], int(self.item.total))
        self.assertEqual(response.json()["cart_total"], int(self.cart.total))
        self.assertEqual(response.json()["cart_count"], 3)
