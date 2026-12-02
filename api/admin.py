from django.contrib import admin

from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "precio", "stock", "categoria", "creado")
    list_filter = ("categoria",)
    search_fields = ("nombre",)
