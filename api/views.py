import socket

from django.views.generic import TemplateView
from rest_framework import viewsets

from .models import Product
from .serializers import ProductSerializer


class ProductViewSet(viewsets.ModelViewSet):
    """CRUD completo: GET/POST /api/products/ y GET/PUT/PATCH/DELETE /api/products/{id}/.

    Filtros opcionales: ?categoria=electronica  ?search=texto
    """

    serializer_class = ProductSerializer

    def get_queryset(self):
        qs = Product.objects.all()
        categoria = self.request.query_params.get("categoria")
        search = self.request.query_params.get("search")
        if categoria:
            qs = qs.filter(categoria=categoria)
        if search:
            qs = qs.filter(nombre__icontains=search)
        return qs


class DashboardView(TemplateView):
    """Interfaz web que consume la API REST y el health check."""

    template_name = "api/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["hostname"] = socket.gethostname()  # útil para ver qué réplica atiende al escalar
        ctx["categorias"] = Product.Category.choices
        return ctx
