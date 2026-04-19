import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.cargo.models import Cargo
from apps.chat.models import ChatRoom, Message
from apps.documents.models import Rating
from apps.notifications.models import Notification
from apps.orders.models import Order
from apps.tracking.models import DriverLocation, Truck
from apps.users.models import Profile


CITY_COORDS = {
    "Toshkent": (41.2995, 69.2401),
    "Samarqand": (39.6542, 66.9597),
    "Buxoro": (39.7681, 64.4556),
    "Namangan": (40.9983, 71.6726),
    "Andijon": (40.7821, 72.3442),
    "Farg'ona": (40.3894, 71.7874),
    "Nukus": (42.4531, 59.6103),
    "Termez": (37.2242, 67.2783),
    "Qarshi": (38.8606, 65.7891),
    "Jizzax": (40.1158, 67.8422),
    "Navoiy": (40.0844, 65.3792),
}


class Command(BaseCommand):
    help = "Seed realistic Uzbekistan logistics sample data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete existing non-superuser data before seeding.",
        )

    def handle(self, *args, **options):
        try:
            with transaction.atomic():
                if options["clear"]:
                    self._clear_existing_data()
                summary = self._seed()
                self._print_summary(summary)
        except Exception as exc:  # pragma: no cover
            self.stderr.write(self.style.ERROR(f"Seeding failed. Rolled back. Error: {exc}"))
            raise

    def _clear_existing_data(self):
        User = get_user_model()
        Rating.objects.all().delete()
        Message.objects.all().delete()
        ChatRoom.objects.all().delete()
        DriverLocation.objects.all().delete()
        Notification.objects.all().delete()
        Order.objects.all().delete()
        Truck.objects.all().delete()
        Cargo.objects.all().delete()
        Profile.objects.all().delete()
        User.objects.filter(is_superuser=False).delete()

    def _seed(self):
        random.seed()
        User = get_user_model()

        suppliers = self._create_suppliers(User)
        buyers = self._create_buyers(User)
        drivers, trucks = self._create_drivers_with_trucks(User)
        admin = self._create_admin(User)
        cargos = self._create_cargo_listings(suppliers)
        orders = self._create_orders(cargos, buyers, drivers, trucks)
        driver_locations = self._create_driver_locations(orders)
        chat_rooms, messages = self._create_chats(orders)
        notifications = self._create_notifications(orders)
        ratings = self._create_ratings(orders)

        return {
            "suppliers": len(suppliers),
            "buyers": len(buyers),
            "drivers": len(drivers),
            "admins": 1 if admin else 0,
            "profiles": Profile.objects.count(),
            "trucks": len(trucks),
            "cargos": len(cargos),
            "orders": len(orders),
            "driver_locations": len(driver_locations),
            "chat_rooms": len(chat_rooms),
            "messages": len(messages),
            "notifications": len(notifications),
            "ratings": len(ratings),
        }

    def _create_suppliers(self, User):
        rows = [
            ("Sardor", "Toshmatov", "sardor@logitrack.uz", "+998901110011", "Sardor Logistics", "Toshkent"),
            ("Dilnoza", "Yusupova", "dilnoza@logitrack.uz", "+998901110022", "Yusupova Cargo", "Samarqand"),
            ("Jahongir", "Karimov", "jahongir@logitrack.uz", "+998901110033", "Karimov Trade", "Buxoro"),
            ("Malika", "Rahimova", "malika@logitrack.uz", "+998901110044", "Rahimova Group", "Andijon"),
            ("Bobur", "Nazarov", "bobur@logitrack.uz", "+998901110055", "Nazarov Export", "Farg'ona"),
        ]
        users = []
        for first, last, email, phone, company, city in rows:
            user = User.objects.create_user(
                username=email, email=email, first_name=first, last_name=last, phone=phone,
                role=User.Role.SUPPLIER, password="Test1234!"
            )
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.company_name = company
            profile.city = city
            profile.country = "UZ"
            profile.address = f"Rating: {random.uniform(4.2, 5.0):.1f}"
            profile.save()
            users.append(user)
        return users

    def _create_buyers(self, User):
        rows = [
            ("Ulugbek", "Sobirov", "ulugbek@logitrack.uz", "+998902220011", "Sobirov Savdo", "Toshkent"),
            ("Zulfiya", "Mirzayeva", "zulfiya@logitrack.uz", "+998902220022", "Mirzayeva LLC", "Samarqand"),
            ("Sherzod", "Xolmatov", "sherzod@logitrack.uz", "+998902220033", "Xolmatov Qurilish", "Buxoro"),
            ("Nargiza", "Tursunova", "nargiza@logitrack.uz", "+998902220044", "Tursunova Trade", "Andijon"),
            ("Otabek", "Ergashev", "otabek@logitrack.uz", "+998902220055", "Ergashev Group", "Farg'ona"),
        ]
        users = []
        for first, last, email, phone, company, city in rows:
            user = User.objects.create_user(
                username=email, email=email, first_name=first, last_name=last, phone=phone,
                role=User.Role.BUYER, password="Test1234!"
            )
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.company_name = company
            profile.city = city
            profile.country = "UZ"
            profile.save()
            users.append(user)
        return users

    def _create_drivers_with_trucks(self, User):
        rows = [
            ("Alisher", "Karimov", "alisher@logitrack.uz", "+998903330011", "01 A 123 BA", "Scania R450", 20, "refrigerator"),
            ("Mansur", "Qodirov", "mansur@logitrack.uz", "+998903330022", "10 B 234 CA", "MAN TGX 18.400", 25, "tent"),
            ("Sanjar", "Xasanov", "sanjar@logitrack.uz", "+998903330033", "20 C 345 DA", "Volvo FH16", 18, "flatbed"),
            ("Behruz", "Tojiboyev", "behruz@logitrack.uz", "+998903330044", "30 D 456 EA", "Mercedes Actros 1845", 22, "container"),
            ("Ravshan", "Normatov", "ravshan@logitrack.uz", "+998903330055", "40 E 567 FA", "DAF XF 480", 30, "tanker"),
        ]
        users, trucks = [], []
        for first, last, email, phone, plate, model_name, cap_ton, truck_type in rows:
            user = User.objects.create_user(
                username=email, email=email, first_name=first, last_name=last, phone=phone,
                role=User.Role.DRIVER, is_driver_approved=True, password="Test1234!"
            )
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.company_name = f"{first} Logistics"
            profile.city = "Toshkent"
            profile.country = "UZ"
            profile.save()
            truck = Truck.objects.create(
                driver=user, plate_number=plate, capacity_kg=Decimal(cap_ton * 1000),
                truck_type=f"{truck_type} | {model_name}", is_active=True
            )
            users.append(user)
            trucks.append(truck)
        return users, trucks

    def _create_admin(self, User):
        admin = User.objects.filter(email="admin@logitrack.uz").first()
        if admin:
            return admin
        admin = User.objects.create_user(
            username="admin@logitrack.uz", email="admin@logitrack.uz",
            first_name="Admin", last_name="LogiTrack", role=User.Role.ADMIN,
            is_staff=True, password="Admin1234!"
        )
        profile, _ = Profile.objects.get_or_create(user=admin)
        profile.company_name = "LogiTrack"
        profile.city = "Toshkent"
        profile.country = "UZ"
        profile.save()
        return admin

    def _create_cargo_listings(self, suppliers):
        entries = [
            ("20 tonna sabzi (Toshkent → Samarqand)", 20000, "agriculture", "Toshkent", "Samarqand"),
            ("50 tonna g'isht", 50000, "construction", "Samarqand", "Buxoro"),
            ("15 tonna paxta", 15000, "agriculture", "Buxoro", "Toshkent"),
            ("30 tonna bug'doy", 30000, "agriculture", "Andijon", "Farg'ona"),
            ("10 tonna meva", 10000, "agriculture", "Farg'ona", "Namangan"),
            ("25 tonna tsement", 25000, "construction", "Qarshi", "Jizzax"),
            ("8 tonna mebel", 8000, "furniture", "Navoiy", "Samarqand"),
            ("40 tonna qum", 40000, "construction", "Nukus", "Buxoro"),
            ("12 tonna temir", 12000, "industrial", "Toshkent", "Andijon"),
            ("18 tonna don", 18000, "agriculture", "Termez", "Qarshi"),
            ("5 tonna elektronika", 5000, "electronics", "Toshkent", "Namangan"),
            ("35 tonna tosh", 35000, "construction", "Samarqand", "Navoiy"),
            ("22 tonna plastik", 22000, "industrial", "Navoiy", "Farg'ona"),
            ("16 tonna kimyo", 16000, "chemical", "Buxoro", "Termez"),
            ("9 tonna qurilish materiallari", 9000, "construction", "Qarshi", "Toshkent"),
        ]
        status_plan = [Cargo.Status.OPEN] * 10 + [Cargo.Status.ASSIGNED] * 3 + [Cargo.Status.CLOSED] * 2
        random.shuffle(status_plan)
        type_map = {
            "agriculture": Cargo.CargoType.BULK, "construction": Cargo.CargoType.GENERAL,
            "industrial": Cargo.CargoType.OVERSIZED, "chemical": Cargo.CargoType.HAZARDOUS,
            "furniture": Cargo.CargoType.GENERAL, "electronics": Cargo.CargoType.REFRIGERATED,
        }
        cargos = []
        for i, (title, weight, raw_type, frm, to) in enumerate(entries):
            plat, plng = CITY_COORDS[frm]
            dlat, dlng = CITY_COORDS[to]
            cargo = Cargo.objects.create(
                owner=suppliers[i % len(suppliers)], title=title, description=f"Seed cargo: {title}",
                cargo_type=type_map[raw_type], weight_kg=Decimal(weight), volume_m3=Decimal(random.randint(10, 80)),
                price_uzs=random.randint(500_000, 5_000_000), pickup_address=frm,
                pickup_lat=Decimal(str(plat)), pickup_lng=Decimal(str(plng)),
                delivery_address=to, delivery_lat=Decimal(str(dlat)), delivery_lng=Decimal(str(dlng)),
                status=status_plan[i]
            )
            created_at = timezone.now() - timedelta(days=random.randint(0, 30))
            Cargo.objects.filter(pk=cargo.pk).update(created_at=created_at, updated_at=created_at)
            cargo.refresh_from_db()
            cargos.append(cargo)
        return cargos

    def _create_orders(self, cargos, buyers, drivers, trucks):
        targets = [c for c in cargos if c.status in (Cargo.Status.ASSIGNED, Cargo.Status.CLOSED)]
        orders = []
        for i in range(10):
            cargo = targets[i % len(targets)]
            if cargo.status == Cargo.Status.CLOSED:
                status = Order.Status.DELIVERED
            else:
                status = random.choice([Order.Status.ACCEPTED, Order.Status.IN_TRANSIT])
            order = Order.objects.create(
                cargo=cargo, buyer=buyers[i % len(buyers)], supplier=cargo.owner,
                driver=drivers[i % len(drivers)], truck=trucks[i % len(trucks)],
                status=status, suggested_price_uzs=cargo.price_uzs, agreed_price_uzs=cargo.price_uzs
            )
            Order.objects.filter(pk=order.pk).update(created_at=cargo.created_at, updated_at=cargo.created_at)
            if status == Order.Status.DELIVERED:
                delivered_at = cargo.created_at + timedelta(hours=random.randint(4, 48))
                Order.objects.filter(pk=order.pk).update(delivered_at=delivered_at)
            order.refresh_from_db()
            orders.append(order)
        return orders

    def _create_driver_locations(self, orders):
        rows = []
        in_transit_orders = [o for o in orders if o.status == Order.Status.IN_TRANSIT][:2]
        for order in in_transit_orders:
            f = random.uniform(0.2, 0.8)
            lat = float(order.cargo.pickup_lat) + (float(order.cargo.delivery_lat) - float(order.cargo.pickup_lat)) * f
            lng = float(order.cargo.pickup_lng) + (float(order.cargo.delivery_lng) - float(order.cargo.pickup_lng)) * f
            rows.append(DriverLocation.objects.create(
                order=order, driver=order.driver, lat=Decimal(str(round(lat, 6))), lng=Decimal(str(round(lng, 6))),
                recorded_at=timezone.now()
            ))
        return rows

    def _create_chats(self, orders):
        phrases = [
            "Assalomu alaykum, yuk tayyor", "Qachon olasiz?", "Bugun soat 14:00 da kelaman",
            "Yuk qabul qilindi, yo'lga chiqdim", "Hozir Jizzaxdaman, 2 soatda yetaman",
            "Rahmat, kutib turamiz", "Yuk yetkazildi, hamma narsa joyida",
        ]
        rooms, msgs = [], []
        for order in orders:
            room = ChatRoom.objects.create(order=order)
            rooms.append(room)
            msg_time = order.created_at
            for i in range(random.randint(5, 10)):
                sender = order.buyer if i % 2 == 0 else (order.driver or order.supplier)
                msg = Message.objects.create(room=room, sender=sender, body=phrases[i % len(phrases)])
                msg_time = msg_time + timedelta(minutes=random.randint(10, 60))
                Message.objects.filter(pk=msg.pk).update(created_at=msg_time)
                msgs.append(msg)
        return rooms, msgs

    def _create_notifications(self, orders):
        created = []
        for order in orders:
            ts = order.created_at
            def mk(user, kind, text, dt):
                read_at = timezone.now() if dt < timezone.now() - timedelta(hours=24) else None
                created.append(Notification.objects.create(
                    user=user, kind=kind, title=text, body=text, payload={"order_id": order.id}, read_at=read_at
                ))
                Notification.objects.filter(pk=created[-1].pk).update(created_at=dt)

            mk(order.buyer, Notification.Kind.ORDER_CREATED, "Buyurtmangiz yaratildi", ts + timedelta(minutes=1))
            mk(order.supplier, Notification.Kind.ORDER_CREATED, "Yangi buyurtma yaratildi", ts + timedelta(minutes=2))
            mk(order.buyer, Notification.Kind.ORDER_ACCEPTED, "Buyurtmangiz qabul qilindi", ts + timedelta(hours=1))
            mk(order.supplier, Notification.Kind.DRIVER_ASSIGNED, "Haydovchi tayinlandi", ts + timedelta(hours=2))
            mk(order.buyer, Notification.Kind.SHIPMENT_STARTED, "Yuk yo'lga chiqdi", ts + timedelta(hours=3))
            mk(order.supplier, Notification.Kind.SHIPMENT_STARTED, "Yuk yo'lga chiqdi", ts + timedelta(hours=3, minutes=5))
            if order.status == Order.Status.DELIVERED:
                mk(order.buyer, Notification.Kind.DELIVERED, "Yuk yetkazildi", ts + timedelta(hours=6))
                mk(order.supplier, Notification.Kind.DELIVERED, "Yuk yetkazildi", ts + timedelta(hours=6, minutes=1))
                if order.driver:
                    mk(order.driver, Notification.Kind.DELIVERED, "Yuk yetkazildi", ts + timedelta(hours=6, minutes=2))
        return created

    def _create_ratings(self, orders):
        buyer_comments = ["Juda yaxshi haydovchi, o'z vaqtida yetkazdi", "Muammo bo'lmadi, tavsiya qilaman"]
        driver_comments = ["Yaxshi mijoz, hamma narsa aniq edi", "Hamkorlik yoqdi"]
        rows = []
        for order in [o for o in orders if o.status == Order.Status.DELIVERED and o.driver]:
            rows.append(Rating.objects.create(
                order=order, from_user=order.buyer, to_user=order.driver,
                score=random.randint(4, 5), comment=random.choice(buyer_comments)
            ))
            rows.append(Rating.objects.create(
                order=order, from_user=order.driver, to_user=order.buyer,
                score=random.randint(4, 5), comment=random.choice(driver_comments)
            ))
        return rows

    def _print_summary(self, summary):
        self.stdout.write(self.style.SUCCESS("Seed completed. Created:"))
        for key in [
            "suppliers", "buyers", "drivers", "admins", "profiles", "trucks",
            "cargos", "orders", "driver_locations", "chat_rooms",
            "messages", "notifications", "ratings",
        ]:
            self.stdout.write(f" - {key}: {summary[key]}")
