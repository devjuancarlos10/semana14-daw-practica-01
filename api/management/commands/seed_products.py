from django.core.management.base import BaseCommand

from api.models import Product

DEMO = [
    ("Laptop Lenovo IdeaPad 5", "2899.90", 8, "electronica"),
    ("Mouse inalámbrico Logitech M185", "59.90", 40, "electronica"),
    ("Monitor LG 24\" IPS", "649.00", 3, "electronica"),
    ("Licuadora Oster 600W", "219.00", 12, "hogar"),
    ("Juego de sábanas 2 plazas", "89.50", 25, "hogar"),
    ("Casaca impermeable", "159.90", 15, "ropa"),
    ("Café orgánico de Chanchamayo 500 g", "32.00", 60, "alimentos"),
    ("Quinua blanca 1 kg", "14.90", 4, "alimentos"),
]


class Command(BaseCommand):
    help = "Carga productos de demostración si la tabla está vacía (idempotente)."

    def handle(self, *args, **options):
        if Product.objects.exists():
            self.stdout.write("seed_products: ya existen productos, no se cargan datos demo")
            return
        Product.objects.bulk_create(
            Product(nombre=n, precio=p, stock=s, categoria=c) for n, p, s, c in DEMO
        )
        self.stdout.write(self.style.SUCCESS(f"seed_products: {len(DEMO)} productos creados"))
