from django.shortcuts import render, get_object_or_404, redirect
from .models import Category, Product
from order.models import Order, OrderItem
from django.views.generic import TemplateView, ListView
from django.db.models import Q, Count, Sum, Avg, Min, Max, F # ORM analytics
from django.views.decorators.http import require_POST
from decimal import Decimal
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.core.paginator import Paginator
from django.contrib.admin.views.decorators import staff_member_required

class TestTemplateView(TemplateView):
    template_name = "main/test.html"


class ProductListView(ListView):
    model = Product
    template_name = "main/index.html"
    context_object_name = "products"
    extra_context = {"title": "Главная страница"}

    def get_queryset(self):
        self.category = self.request.GET.get("category", "all")
        self.searchText = self.request.GET.get("text", "").strip()
        products = Product.objects.filter(available=True).select_related("category")
        if (self.category != "all"):
            products = products.filter(category__slug=self.category)
        if (self.searchText != ""):
            products = products.filter(
                Q(name__icontains=self.searchText)
                | Q(description__icontains=self.searchText)
                | Q(category__name__icontains=self.searchText)
            )
        self.sort = self.request.GET.get("sort", "")
        oredering = {
            "price_asc": "price",
            "price_desc": "-price",
        }
        selected_option = oredering.get(self.sort, "id")
        if selected_option != "id":
            products = products.order_by(selected_option, "id")
        else:
            products = products.order_by(selected_option)
        self.products_paginator = Paginator(products, 4)
        self.page_number = self.request.GET.get("page", "")
        self.page = self.products_paginator.get_page(self.page_number)
        return products

    def get_context_data(self, **kwargs):
        # numbers = list(range(1, 14))
        # print(numbers)
        # paginator = Paginator(numbers, 13)
        # print(paginator)
        # print(paginator.object_list)
        # print(paginator.count)
        # print(paginator.num_pages)

        # page = paginator.get_page(1)
        # print(page)
        # print(page.object_list)
        # print(page.number)
        # print(page.has_next())
        # print(page.has_previous())
        # print(page.has_other_pages())
        context = super().get_context_data(**kwargs)
        context["title"] = "Главная страница"
        context["categories"] = Category.objects.all().prefetch_related("categories")
        context["category_select"] = self.category
        context["search_text"] = self.searchText
        context["sort_selected"] = self.sort
        context["products_paginator"] = self.products_paginator
        context["page_number"] = self.page_number
        context["page"] = self.page
        print(self.products_paginator.object_list)
        print(self.products_paginator.get_page(1).object_list)

        params = self.request.GET.copy()
        params.pop("page", None)
        params = params.urlencode()
        context["params"] = params

        return context
        

def product_detail(request, pk, slug):
    product = get_object_or_404(Product, pk=pk, slug=slug)
    context = {
        "product": product
    }
    return render(request, "main/product_detail.html", context)

@require_POST
def add_cart(request, product_id):
    cart = request.session.get("cart", {})
    product_id = str(product_id)

    if product_id in cart:
        cart[product_id] += 1
    else:
        cart[product_id] = 1
    
    request.session["cart"] = cart
    return redirect('cart_detail')


@require_POST
def add_to_compare(request, product_id):
    """Добавляет товар в список сравнения в сессии (не более двух)."""
    product = get_object_or_404(Product, pk=product_id, available=True)
    compare_ids = request.session.get("compare", [])
    # Сессия может содержать устаревшие или некорректные значения.
    compare_ids = [str(item) for item in compare_ids if str(item).isdigit()]
    product_id_str = str(product.id)

    if product_id_str in compare_ids:
        messages.info(request, "Этот товар уже в сравнении.")
    elif len(compare_ids) >= 2:
        messages.warning(request, "Сначала уберите один товар из сравнения")
    else:
        compare_ids.append(product_id_str)
        request.session["compare"] = compare_ids
        request.session.modified = True
        messages.success(request, "Товар добавлен к сравнению.")

    return redirect("main")


def compare_products(request):
    compare_ids = request.session.get("compare", [])
    compare_ids = [str(item) for item in compare_ids if str(item).isdigit()]
    products_by_id = Product.objects.filter(id__in=compare_ids)
    products_map = {str(product.id): product for product in products_by_id}
    products = [products_map[item] for item in compare_ids if item in products_map]

    # Удаляем из сессии товары, которые уже отсутствуют в базе.
    valid_ids = [str(product.id) for product in products]
    if valid_ids != compare_ids:
        request.session["compare"] = valid_ids
        request.session.modified = True

    return render(request, "main/compare.html", {"products": products})


@require_POST
def remove_from_compare(request, product_id):
    compare_ids = [str(item) for item in request.session.get("compare", [])]
    product_id_str = str(product_id)
    if product_id_str in compare_ids:
        compare_ids.remove(product_id_str)
        messages.success(request, "Товар убран из сравнения.")
    request.session["compare"] = compare_ids
    request.session.modified = True
    return redirect("compare_products")


def detail_cart(request):
    cart = request.session.get("cart", {})

    products = Product.objects.filter(id__in=cart.keys())

    items = []
    total_price = Decimal("0.00")
    total_quantity = 0

    for product in products:
        quantity = cart[str(product.id)]
        item_total = product.price * quantity # Decimal

        items.append({
            "product": product,
            "quntity": quantity,
            "item_total": item_total
        })
        total_price += item_total
        total_quantity += quantity
    
    context = {
        "total_price": total_price,
        "total_quantity": total_quantity,
        "items": items
    }

    return render(request, 'main/cart_detail.html', context)


def register(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')
    else:
        form = UserCreationForm()

    context = {
        "form": form
    }

    return render(request, "main/register.html", context)


def accounts_profile(request):
    return redirect('main')

@staff_member_required
def statistics(request):
    """Live store analytics; available only to authenticated staff users."""
    stats = Product.objects.aggregate(
        total=Count("id"),
        average=Avg("price"),
        cheapest=Min("price"),
        highest=Max("price"),
    )
    expensive_count = Product.objects.filter(price__gt=50000).count()

    DONE = "completed"
    sold = OrderItem.objects.filter(order__status=DONE)
    sales = sold.aggregate(total=Sum(F("price") * F("quantity"), default=0))

    categories = Category.objects.annotate(
        product_count=Count("categories"),
        average_price=Avg("categories__price"),
        cheapest=Min("categories__price"),
        highest=Max("categories__price"),
    ).order_by("name")

    statuses = Order.objects.values("status").annotate(
        total=Count("id")
    ).order_by("-total", "status")
    status_labels = dict(Order.STATUS_CHOICES)
    for row in statuses:
        row["label"] = status_labels.get(row["status"], row["status"])

    popular = sold.values("product_id", "product__name").annotate(
        total_sold=Sum("quantity")
    ).order_by("-total_sold", "product_id")[:5]

    context = {
        "stats": stats,
        "sales": sales,
        "categories": categories,
        "statuses": statuses,
        "popular": popular,
        "order_count": Order.objects.count(),
        "category_count": Category.objects.count(),
        "expensive_count": expensive_count,
    }
    return render(request, "main/statistics.html", context)


statistics_view = statistics
