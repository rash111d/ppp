# PostgreSQL и аналитика магазина

## В проекте
- Приложения и модели сохранены: `main` (Category, Product), `order` (Order, OrderItem).
- Для заказов добавлен статус `new/completed/cancelled`; завершённый — `completed`.
- Поиск каталога ищет по названию, описанию и категории.
- Каталог использует `select_related("category")`; обратная связь категорий — `prefetch_related("categories")`.
- Добавлена `/statistics/`, доступная только вошедшим сотрудникам `is_staff=True`.
- Оформление заказа обёрнуто в `transaction.atomic()`.

## ВАЖНО: сначала сохраните SQLite
Не удаляйте `db.sqlite3`. Команды выполняйте из папки рядом с `manage.py`.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python -X utf8 manage.py shell
```

В Django Shell зафиксируйте исходные количества:
```python
from main.models import Category, Product
from order.models import Order, OrderItem
for model in (Category, Product, Order, OrderItem):
    print(model.__name__, model.objects.count())
exit()
```

Экспортируйте данные из SQLite (до создания `.env` с PostgreSQL):
```powershell
python -X utf8 manage.py dumpdata --natural-foreign --exclude contenttypes --exclude auth.permission --exclude sessions --output data.json
```

## PostgreSQL / pgAdmin
Создайте роль `shop_user` с LOGIN и паролем, без SUPERUSER. Создайте базу `shop_db` с владельцем `shop_user`.
Затем скопируйте `.env.example` в `.env` и укажите пароль роли. Сгенерируйте собственный SECRET_KEY.

```powershell
Copy-Item .env.example .env
notepad .env
```

После заполнения `.env` Django переключится на PostgreSQL. Установите структуру и загрузите экспорт ОДИН РАЗ:
```powershell
python manage.py check
python manage.py showmigrations
python manage.py migrate
python -X utf8 manage.py loaddata data.json
```

Проверьте базу и роль:
```powershell
python manage.py shell
from django.db import connection
with connection.cursor() as cursor:
    cursor.execute("SELECT current_database(), current_user")
    print(cursor.fetchone())
exit()
```
Ожидается `('shop_db', 'shop_user')`. Сравните четыре количества с SQLite. Не выполняйте `loaddata` повторно поверх уже загруженных записей.

## Миграция статуса
Включена миграция `order/0003_order_status.py`. Она добавляет `status` со значением по умолчанию `new` для прежних заказов.
В админке измените статусы учебных заказов на `completed` или `cancelled`. Для доступа к аналитике откройте пользователя в `/admin/` и включите `Staff status`.

## Аналитика
Войдите сотрудником и откройте `http://127.0.0.1:8000/statistics/`. Обычный пользователь и гость должны получить перенаправление на страницу входа. Показатели рассчитываются запросами ORM при каждом открытии страницы.

## Важные реальные имена полей
В отличие от универсального примера задания, в этом магазине используется `Product.name`, а не `title`; `Category.name`, а не `title`. У `Product.category` задан `related_name="categories"`. Заказы находятся в приложении `order`, а не `app`.

## Проверка транзакции и запросов
Эксперимент `transaction.atomic()` из задания можно выполнить в Django Shell. Для SQL-замеров используйте `connection`, `reset_queries`, `select_related("category")`, а для обратной связи категорий — `prefetch_related("categories")`. Числа замеров и результаты переноса запишите в `lab_notes.txt` после фактического запуска PostgreSQL.

## Сдача
В архиве не должно быть `.env`, `data.json`, `db.sqlite3` и `.venv`. Сохраните `media/`, исходный код, миграции, `requirements.txt`, `.env.example`, `README_POSTGRESQL.md`, `lab_notes.txt` и скриншот страницы статистики.

### Точные команды ORM для этого проекта

В Django Shell:
```python
from django.db import connection, reset_queries
from main.models import Product, Category
from order.models import Order, OrderItem
from django.db.models import Count, Sum, Avg, Min, Max, F

# Сумма одной позиции
lines = OrderItem.objects.annotate(line_total=F("price") * F("quantity"))
print(list(lines.values("order_id", "line_total")))

# Сравнить SQL-количество запросов для товаров и категорий
reset_queries()
for product in Product.objects.filter(category__isnull=False):
    _ = product.category.name
print("без select_related:", len(connection.queries))
reset_queries()
for product in Product.objects.filter(category__isnull=False).select_related("category"):
    _ = product.category.name
print("с select_related:", len(connection.queries))

# Обратная связь Category -> Product называется categories
reset_queries()
for category in Category.objects.all():
    list(category.categories.all())
print("без prefetch_related:", len(connection.queries))
reset_queries()
for category in Category.objects.all().prefetch_related("categories"):
    list(category.categories.all())
print("с prefetch_related:", len(connection.queries))

# Контрольные показатели
stats = Product.objects.aggregate(total=Count("id"), average=Avg("price"), cheapest=Min("price"), highest=Max("price"))
print(stats)
sold = OrderItem.objects.filter(order__status="completed")
print(sold.aggregate(total=Sum(F("price") * F("quantity"), default=0)))
print(list(sold.values("product_id", "product__name").annotate(total_sold=Sum("quantity")).order_by("-total_sold", "product_id")[:5]))
```

### Проверка транзакции
```python
from django.db import transaction
from django.db.models import F
from main.models import Product
item = Product.objects.first()
before = item.price
try:
    with transaction.atomic():
        Product.objects.filter(pk=item.pk).update(price=F("price") + 100)
        item.refresh_from_db()
        print("Внутри блока:", item.price)
        raise ValueError("Учебный откат")
except ValueError as error:
    print(error)
item.refresh_from_db()
print("До и после:", before, item.price)
```
