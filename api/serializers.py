from rest_framework import serializers

from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    categoria_display = serializers.CharField(source="get_categoria_display", read_only=True)

    class Meta:
        model = Product
        fields = ["id", "nombre", "precio", "stock", "categoria", "categoria_display", "creado", "actualizado"]
        read_only_fields = ["id", "creado", "actualizado"]

    def validate_nombre(self, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("El nombre debe tener al menos 2 caracteres.")
        return value
