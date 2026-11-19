from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import EntradaForm, MaterialForm, PedidoForm, SolicitanteForm
from .models import Material, Movimentacao, Pedido, Perfil


def gerente_required(view):
    # so deixa entrar quem e da gerencia (is_staff), o resto toma 403
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


def tela_form(request, form, titulo, botao, voltar='catalogo'):
    return render(request, 'estoque/form.html',
                  {'form': form, 'titulo': titulo, 'botao': botao, 'voltar': voltar})


# telas de todo mundo
@login_required
def catalogo(request):
    busca = request.GET.get('q', '').strip()
    materiais = Material.objects.all()
    if busca:
        materiais = materiais.filter(Q(nome__icontains=busca) | Q(codigo__icontains=busca))
    return render(request, 'estoque/catalogo.html', {'materiais': materiais, 'busca': busca})


# telas do solicitante
@login_required
def novo_pedido(request):
    perfil = getattr(request.user, 'perfil', None)
    if perfil is None:
        messages.error(request, 'Sua conta não tem setor cadastrado. Fale com a gerência.')
        return redirect('catalogo')
    if not Material.objects.filter(saldo__gt=0).exists():
        messages.error(request, 'Nenhum material com estoque disponível no momento.')
        return redirect('catalogo')
    form = PedidoForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        pedido = form.save(commit=False)
        pedido.solicitante = request.user
        pedido.setor = perfil.setor
        pedido.save()
        messages.success(request, 'Pedido enviado. Ele está pendente de análise.')
        return redirect('meus_pedidos')
    return tela_form(request, form, 'Novo pedido', 'Enviar pedido')


@login_required
def meus_pedidos(request):
    pedidos = Pedido.objects.filter(solicitante=request.user).select_related('material', 'decidido_por')
    return render(request, 'estoque/meus_pedidos.html', {'pedidos': pedidos})


# telas da gerencia
@gerente_required
def gerencia_pedidos(request):
    base = Pedido.objects.select_related('material', 'solicitante', 'setor', 'decidido_por')
    return render(request, 'estoque/gerencia_pedidos.html', {
        'pendentes': base.filter(status=Pedido.PENDENTE).order_by('data'),
        'decididos': base.exclude(status=Pedido.PENDENTE).order_by('-decidido_em')[:30],
    })


@gerente_required
@require_POST
@transaction.atomic
def atender_pedido(request, pk):
    pedido = get_object_or_404(Pedido.objects.select_for_update(), pk=pk)
    if pedido.status != Pedido.PENDENTE:
        messages.error(request, f'O pedido #{pedido.pk} já foi decidido.')
        return redirect('gerencia_pedidos')
    material = Material.objects.select_for_update().get(pk=pedido.material_id)
    if pedido.quantidade > material.saldo:
        messages.error(request, f'Saldo insuficiente para o pedido #{pedido.pk}: '
                                f'saldo atual {material.saldo}, solicitado {pedido.quantidade}. '
                                'O pedido continua pendente.')
        return redirect('gerencia_pedidos')
    material.saldo -= pedido.quantidade
    material.save()
    pedido.status = Pedido.ATENDIDO
    pedido.decidido_por = request.user
    pedido.decidido_em = timezone.now()
    pedido.save()
    Movimentacao.objects.create(material=material, tipo=Movimentacao.SAIDA,
                                quantidade=pedido.quantidade, responsavel=request.user, pedido=pedido)
    messages.success(request, f'Pedido #{pedido.pk} atendido. Novo saldo de {material.nome}: {material.saldo}.')
    return redirect('gerencia_pedidos')


@gerente_required
@require_POST
@transaction.atomic
def recusar_pedido(request, pk):
    pedido = get_object_or_404(Pedido.objects.select_for_update(), pk=pk)
    motivo = request.POST.get('motivo', '').strip()
    if pedido.status != Pedido.PENDENTE:
        messages.error(request, f'O pedido #{pedido.pk} já foi decidido.')
    elif not motivo:
        messages.error(request, f'Informe o motivo para recusar o pedido #{pedido.pk}.')
    else:
        pedido.status = Pedido.RECUSADO
        pedido.motivo_recusa = motivo
        pedido.decidido_por = request.user
        pedido.decidido_em = timezone.now()
        pedido.save()
        messages.success(request, f'Pedido #{pedido.pk} recusado.')
    return redirect('gerencia_pedidos')


@gerente_required
@transaction.atomic
def nova_entrada(request):
    form = EntradaForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        material = Material.objects.select_for_update().get(pk=form.cleaned_data['material'].pk)
        qtd = form.cleaned_data['quantidade']
        material.saldo += qtd
        material.save()
        Movimentacao.objects.create(material=material, tipo=Movimentacao.ENTRADA,
                                    quantidade=qtd, responsavel=request.user)
        messages.success(request, f'Entrada de {qtd} registrada. Novo saldo de {material.nome}: {material.saldo}.')
        return redirect('nova_entrada')
    return tela_form(request, form, 'Registrar entrada de material', 'Registrar entrada')


@gerente_required
def materiais(request):
    return render(request, 'estoque/materiais.html', {'materiais': Material.objects.all()})


@gerente_required
def material_form(request, pk=None):
    material = get_object_or_404(Material, pk=pk) if pk else None
    form = MaterialForm(request.POST or None, instance=material)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Material salvo.')
        return redirect('materiais')
    titulo = 'Editar material' if material else 'Novo material'
    return tela_form(request, form, titulo, 'Salvar', voltar='materiais')


@gerente_required
def solicitantes(request):
    perfis = Perfil.objects.select_related('usuario', 'setor').order_by('usuario__first_name')
    return render(request, 'estoque/solicitantes.html', {'perfis': perfis})


@gerente_required
@transaction.atomic
def solicitante_novo(request):
    form = SolicitanteForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        d = form.cleaned_data
        usuario = User.objects.create_user(username=d['username'], password=d['password'],
                                           first_name=d['first_name'], last_name=d['last_name'])
        Perfil.objects.create(usuario=usuario, setor=d['setor'])
        messages.success(request, f'Solicitante {usuario.username} cadastrado.')
        return redirect('solicitantes')
    return tela_form(request, form, 'Novo solicitante', 'Cadastrar', voltar='solicitantes')


@gerente_required
def movimentacoes(request):
    lista = Movimentacao.objects.select_related('material', 'responsavel', 'pedido__solicitante')[:100]
    return render(request, 'estoque/movimentacoes.html', {'lista': lista})