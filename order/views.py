from django.shortcuts import render, redirect, get_object_or_404
from .models import OrderItem, Order
from main.models import Product
from .forms import OrderForm
from django.contrib.auth.decorators import login_required
from django.db import transaction


def create_order(request):
    cart = request.session.get("cart", {})
    if not cart:
        return redirect('main')
    error = ''
    if request.method == "POST":
        form = OrderForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            if request.user.is_authenticated:
                order.user = request.user
            with transaction.atomic():
                order.save()
                products = Product.objects.filter(id__in=cart.keys())
                products_by_id = {str(product.id): product for product in products}
                for product_id, quantity in cart.items():
                    product = products_by_id.get(str(product_id))
                    if product is None:
                        raise Product.DoesNotExist(f"Товар {product_id} больше не существует")
                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        price=product.price,
                        quantity=quantity
                    )
            del request.session["cart"]

            return redirect('main')
        else:
            error = 'Не верные данные!'
    else:
        form = OrderForm()
    
    context = {
        "form": form,
        "error": error
    }

    return render(request, "order/create_order.html", context)


@login_required
def my_orders(request):
    orders = Order.objects.filter(user=request.user)
    context = {
        "orders": orders
    }

    return render(request, "main/my_orders.html", context)
