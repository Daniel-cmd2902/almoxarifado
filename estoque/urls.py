from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='estoque/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('', views.catalogo, name='catalogo'),

    path('pedidos/novo/', views.novo_pedido, name='novo_pedido'),
    path('pedidos/meus/', views.meus_pedidos, name='meus_pedidos'),

    path('gerencia/pedidos/', views.gerencia_pedidos, name='gerencia_pedidos'),
    path('gerencia/pedidos/<int:pk>/atender/', views.atender_pedido, name='atender_pedido'),
    path('gerencia/pedidos/<int:pk>/recusar/', views.recusar_pedido, name='recusar_pedido'),
    path('gerencia/entradas/nova/', views.nova_entrada, name='nova_entrada'),
    path('gerencia/materiais/', views.materiais, name='materiais'),
    path('gerencia/materiais/novo/', views.material_form, name='material_novo'),
    path('gerencia/materiais/<int:pk>/editar/', views.material_form, name='material_editar'),
    path('gerencia/solicitantes/', views.solicitantes, name='solicitantes'),
    path('gerencia/solicitantes/novo/', views.solicitante_novo, name='solicitante_novo'),
    path('gerencia/movimentacoes/', views.movimentacoes, name='movimentacoes'),
]