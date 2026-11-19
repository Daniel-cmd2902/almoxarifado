from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from .models import Material, Movimentacao, Pedido, Perfil, Setor


class DemonstracaoTest(TestCase):
    def setUp(self):
        setor1 = Setor.objects.create(nome='Informatica')
        setor2 = Setor.objects.create(nome='Biblioteca')
        self.g = User.objects.create_user('gerente', password='x', is_staff=True)
        self.s1 = User.objects.create_user('solicitante1', password='x')
        self.s2 = User.objects.create_user('solicitante2', password='x')
        Perfil.objects.create(usuario=self.s1, setor=setor1)
        Perfil.objects.create(usuario=self.s2, setor=setor2)
        self.m = Material.objects.create(codigo='PAP-A4', nome='Resma de papel A4',
                                         categoria='Papelaria', unidade='Resma')

    def cliente(self, nome):
        c = Client()
        self.assertTrue(c.login(username=nome, password='x'))
        return c

    def saldo(self):
        self.m.refresh_from_db()
        return self.m.saldo

    def test_demonstracao_completa(self):
        g, c1, c2 = self.cliente('gerente'), self.cliente('solicitante1'), self.cliente('solicitante2')

        # Passo 1: entrada de 1 unidade (quantidade 0 deve ser rejeitada)
        g.post(reverse('nova_entrada'), {'material': self.m.pk, 'quantidade': 0})
        self.assertEqual(self.saldo(), 0)
        g.post(reverse('nova_entrada'), {'material': self.m.pk, 'quantidade': 1})
        self.assertEqual(self.saldo(), 1)
        ent = Movimentacao.objects.get(tipo='E')
        self.assertEqual(ent.responsavel, self.g)

        # Passo 2: dois pedidos pendentes, saldo continua 1, cada um ve so o seu
        dados = {'material': self.m.pk, 'quantidade': 1, 'justificativa': 'Preciso'}
        c1.post(reverse('novo_pedido'), dados)
        c2.post(reverse('novo_pedido'), dados)
        self.assertEqual(self.saldo(), 1)
        p1, p2 = Pedido.objects.order_by('pk')
        self.assertEqual(p1.solicitante, self.s1)
        self.assertEqual(p1.setor.nome, 'Informatica')
        r1 = c1.get(reverse('meus_pedidos'))
        r2 = c2.get(reverse('meus_pedidos'))
        self.assertEqual([p.pk for p in r1.context['pedidos']], [p1.pk])
        self.assertEqual([p.pk for p in r2.context['pedidos']], [p2.pk])

        # Passo 3: atender o primeiro
        g.post(reverse('atender_pedido', args=[p1.pk]))
        p1.refresh_from_db()
        self.assertEqual(p1.status, Pedido.ATENDIDO)
        self.assertEqual(p1.decidido_por, self.g)
        self.assertIsNotNone(p1.decidido_em)
        self.assertEqual(self.saldo(), 0)
        saida = Movimentacao.objects.get(tipo='S')
        self.assertEqual(saida.pedido, p1)
        self.assertEqual(saida.responsavel, self.g)

        # Atender de novo o mesmo pedido nao da baixa duas vezes
        g.post(reverse('atender_pedido', args=[p1.pk]))
        self.assertEqual(self.saldo(), 0)
        self.assertEqual(Movimentacao.objects.filter(tipo='S').count(), 1)

        # Passo 4: segundo pedido, saldo insuficiente, continua pendente
        resp = g.post(reverse('atender_pedido', args=[p2.pk]), follow=True)
        p2.refresh_from_db()
        self.assertEqual(p2.status, Pedido.PENDENTE)
        self.assertEqual(self.saldo(), 0)
        self.assertContains(resp, 'Saldo insuficiente')

        # Passo 5: nova entrada e atender o segundo
        g.post(reverse('nova_entrada'), {'material': self.m.pk, 'quantidade': 1})
        self.assertEqual(self.saldo(), 1)
        g.post(reverse('atender_pedido', args=[p2.pk]))
        p2.refresh_from_db()
        self.assertEqual(p2.status, Pedido.ATENDIDO)
        self.assertEqual(self.saldo(), 0)

        # Passo 6: solicitante nao acessa rotas da gerencia (403)
        self.assertEqual(c1.get(reverse('gerencia_pedidos')).status_code, 403)
        self.assertEqual(c1.get(reverse('nova_entrada')).status_code, 403)
        self.assertEqual(c1.post(reverse('nova_entrada'),
                                 {'material': self.m.pk, 'quantidade': 5}).status_code, 403)
        self.assertEqual(self.saldo(), 0)

    def test_pedido_sem_estoque_bloqueado(self):
        c1 = self.cliente('solicitante1')
        dados = {'material': self.m.pk, 'quantidade': 1, 'justificativa': 'x'}
        # saldo 0: nem abre o formulario, e POST direto tambem nao cria pedido
        resp = c1.get(reverse('novo_pedido'))
        self.assertRedirects(resp, reverse('catalogo'))
        c1.post(reverse('novo_pedido'), dados)
        self.assertEqual(Pedido.objects.count(), 0)

        outro = Material.objects.create(codigo='CAN-AZ', nome='Caneta azul', categoria='Papelaria',
                                        unidade='Unidade', saldo=3)
        resp = c1.get(reverse('novo_pedido'))
        opcoes = list(resp.context['form'].fields['material'].queryset)
        self.assertEqual(opcoes, [outro])  # material sem saldo nao aparece

        c1.post(reverse('novo_pedido'), dados)  # material sem saldo
        resp = c1.post(reverse('novo_pedido'), {**dados, 'material': outro.pk, 'quantidade': 4})
        self.assertContains(resp, 'So tem 3 no estoque')
        self.assertEqual(Pedido.objects.count(), 0)

        c1.post(reverse('novo_pedido'), {**dados, 'material': outro.pk, 'quantidade': 3})
        self.assertEqual(Pedido.objects.count(), 1)

    def test_recusa_exige_motivo(self):
        Material.objects.filter(pk=self.m.pk).update(saldo=1)
        c1, g = self.cliente('solicitante1'), self.cliente('gerente')
        c1.post(reverse('novo_pedido'),
                {'material': self.m.pk, 'quantidade': 1, 'justificativa': 'x'})
        p = Pedido.objects.get()
        g.post(reverse('recusar_pedido', args=[p.pk]), {'motivo': ''})
        p.refresh_from_db()
        self.assertEqual(p.status, Pedido.PENDENTE)
        g.post(reverse('recusar_pedido', args=[p.pk]), {'motivo': 'Sem verba'})
        p.refresh_from_db()
        self.assertEqual(p.status, Pedido.RECUSADO)
        self.assertEqual(p.motivo_recusa, 'Sem verba')
        self.assertEqual(p.decidido_por, self.g)

    def test_pedido_quantidade_invalida(self):
        Material.objects.filter(pk=self.m.pk).update(saldo=1)
        c1 = self.cliente('solicitante1')
        c1.post(reverse('novo_pedido'),
                {'material': self.m.pk, 'quantidade': 0, 'justificativa': 'x'})
        self.assertEqual(Pedido.objects.count(), 0)

    def test_login_obrigatorio(self):
        for nome in ['catalogo', 'meus_pedidos', 'gerencia_pedidos', 'nova_entrada']:
            resp = Client().get(reverse(nome))
            self.assertEqual(resp.status_code, 302)
            self.assertIn('/login/', resp['Location'])
