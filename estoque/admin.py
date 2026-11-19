from django.contrib import admin
from .models import Setor, Perfil, Material, Pedido, Movimentacao

admin.site.register(Setor)
admin.site.register(Perfil)


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nome", "categoria", "unidade", "saldo")
    search_fields = ("codigo", "nome")


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ("id", "material", "quantidade", "solicitante", "setor", "status", "data")
    list_filter = ("status",)


@admin.register(Movimentacao)
class MovimentacaoAdmin(admin.ModelAdmin):
    list_display = ("data", "tipo", "material", "quantidade", "responsavel")
    list_filter = ("tipo",)