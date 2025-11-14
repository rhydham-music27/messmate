import random
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import User
from restaurants.models import Restaurant, MenuItem
from datetime import datetime, timedelta, time

NAMES = [
    ("Spice Junction", "Authentic Indian cuisine with a modern twist"),
    ("Campus Bites", "Quick and tasty meals for students on the go"),
    ("Green Bowl", "Healthy salads, bowls, and wraps"),
    ("Pasta Punto", "Fresh pasta and Italian favorites"),
    ("Sizzler Shack", "Grilled specials and sizzlers"),
]

MENU_ITEMS = [
    ("Veg Burger", "Juicy veg patty with fresh veggies", Decimal("99.00"), MenuItem.Category.SNACK, True, False, 10),
    ("Chicken Burger", "Grilled chicken with cheese", Decimal("149.00"), MenuItem.Category.SNACK, True, False, 12),
    ("Masala Dosa", "Crispy dosa with spicy potato filling", Decimal("120.00"), MenuItem.Category.MAIN_COURSE, True, True, 15),
    ("Paneer Wrap", "Soft wrap with paneer tikka", Decimal("130.00"), MenuItem.Category.SNACK, True, True, 8),
    ("Cold Coffee", "Chilled coffee with ice cream", Decimal("80.00"), MenuItem.Category.BEVERAGE, True, False, 3),
    ("Gulab Jamun", "Soft and sweet", Decimal("60.00"), MenuItem.Category.DESSERT, True, True, 2),
]

class Command(BaseCommand):
    help = "Seed dummy restaurant data with sample owners and menu items"

    def add_arguments(self, parser):
        parser.add_argument("--owners", type=int, default=2, help="Number of restaurant owners to create")
        parser.add_argument("--restaurants", type=int, default=5, help="Number of restaurants to create")
        parser.add_argument("--per_restaurant_items", type=int, default=6, help="Menu items per restaurant")
        parser.add_argument("--clear", action="store_true", help="Delete existing Restaurants and MenuItems before seeding")

    def handle(self, *args, **options):
        owners_count = int(options["owners"]) or 0
        restaurants_count = int(options["restaurants"]) or 0
        items_per_restaurant = int(options["per_restaurant_items"]) or 0
        clear = bool(options["clear"]) or False

        if clear:
            self.stdout.write(self.style.WARNING("Clearing existing restaurants and menu items..."))
            MenuItem.objects.all().delete()
            Restaurant.objects.all().delete()

        owners = self._ensure_owners(owners_count)
        self.stdout.write(self.style.SUCCESS(f"Ensured {len(owners)} owners."))

        created_restaurants = []
        for i in range(restaurants_count):
            owner = random.choice(owners)
            name, desc = random.choice(NAMES)
            name = f"{name} #{i+1}"
            # Decide opening/closing times
            now = timezone.localtime().time()
            open_now = random.random() < 0.5  # ~50% should be open now
            if open_now:
                # Create a window around 'now'
                open_delta_hours = random.randint(1, 4)
                close_delta_hours = random.randint(2, 6)
                base = timezone.localtime().replace(minute=0, second=0, microsecond=0)
                open_dt = (base - timedelta(hours=open_delta_hours))
                close_dt = (base + timedelta(hours=close_delta_hours))
                opening_time = open_dt.time()
                closing_time = close_dt.time()
            else:
                # Random day schedule (non-overnight) or overnight schedule
                if random.random() < 0.7:
                    # Day schedule between 06:00 and 23:00
                    oh = random.randint(6, 14)
                    ch = random.randint(max(oh + 6, 18), 23)
                    opening_time = time(hour=oh, minute=random.choice([0, 30]))
                    closing_time = time(hour=ch, minute=random.choice([0, 30]))
                else:
                    # Overnight schedule e.g., 18:00 to 03:00
                    oh = random.randint(18, 23)
                    ch = random.randint(0, 5)
                    opening_time = time(hour=oh, minute=random.choice([0, 30]))
                    closing_time = time(hour=ch, minute=random.choice([0, 30]))
            rest = Restaurant.objects.create(
                name=name,
                description=desc,
                owner=owner,
                address=f"{random.randint(1, 200)}, College Road, City-{random.randint(100,999)}",
                phone_number=f"9{random.randint(100000000, 999999999)}",
                email=f"{name.lower().replace(' ', '_').replace('#','')}@example.com",
                opening_time=opening_time,
                closing_time=closing_time,
                is_active=True,
                average_rating=Decimal("4.20"),
                total_reviews=random.randint(0, 100),
            )
            created_restaurants.append(rest)
            self._create_menu_items(rest, items_per_restaurant)

        self.stdout.write(self.style.SUCCESS(f"Created {len(created_restaurants)} restaurants with menu items."))

    def _ensure_owners(self, count):
        owners = list(User.objects.filter(role=User.Role.RESTAURANT_OWNER)[:count])
        needed = max(0, count - len(owners))
        for i in range(needed):
            idx = User.objects.count() + 1
            u = User.objects.create_user(
                username=f"owner{idx}",
                email=f"owner{idx}@example.com",
                password="OwnerPass!23",
                role=User.Role.RESTAURANT_OWNER,
                first_name="Owner",
                last_name=str(idx),
                phone_number=f"98{random.randint(10000000, 99999999)}",
            )
            owners.append(u)
        return owners

    def _create_menu_items(self, restaurant, items_per_restaurant):
        samples = random.sample(MENU_ITEMS, k=min(items_per_restaurant, len(MENU_ITEMS)))
        for name, desc, price, cat, avail, veg, prep in samples:
            MenuItem.objects.create(
                restaurant=restaurant,
                name=name,
                description=desc,
                price=price,
                category=cat,
                is_available=avail,
                is_vegetarian=veg,
                preparation_time=prep,
            )
