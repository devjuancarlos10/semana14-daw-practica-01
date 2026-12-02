from django.core.validators import MinValueValidator
from django.db import models


class Product(models.Model):
    """Producto del catálogo del microservicio product_service."""

    class Category(models.TextChoices):
        ELECTRONICA = "electronica", "Electrónica"
        HOGAR = "hogar", "Hogar"
        ROPA = "ropa", "Ropa"
        ALIMENTOS = "alimentos", "Alimentos"
        OTROS = "otros", "Otros"

    nombre = models.CharField(max_length=120)
    precio = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    stock = models.PositiveIntegerField(default=0)
    categoria = models.CharField(max_length=20, choices=Category.choices, default=Category.OTROS)
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado"]
        verbose_name = "producto"
        verbose_name_plural = "productos"

    def __str__(self) -> str:
        return f"{self.nombre} (S/ {self.precio})"
