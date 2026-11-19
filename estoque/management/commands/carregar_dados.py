from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from estoque.models import Material, Perfil, Setor


class Command(BaseCommand):
    help = 'Carrega dados fictícios para a demonstração'

    def handle(self, *args, **options):
        info, _ = Setor.objects.get_or_create(nome='Coordenação de Informática')
        bib, _ = Setor.objects.get_or_create(nome='Biblioteca')

        g, _ = User.objects.get_or_create(username='gerente', defaults={
            'first_name': 'Gerente', 'last_name': 'Almoxarifado', 'is_staff': True, 'is_superuser': True})
        g.is_staff = True
        g.set_password('Gerente@2026')
        g.save()

        for user, nome, sobrenome, setor, senha in [
                ('solicitante1', 'Ana', 'Silva', info, 'Solic@2026'),
                ('solicitante2', 'Bruno', 'Costa', bib, 'Solic@2026'),
                ('usuario', 'Carlos', 'Souza', info, 'Usuario@2026')]:
            u, _ = User.objects.get_or_create(username=user, defaults={
                'first_name': nome, 'last_name': sobrenome})
            u.set_password(senha)
            u.save()
            Perfil.objects.update_or_create(usuario=u, defaults={'setor': setor})

        for cod, nome, cat, un, saldo in [('PAP-A4', 'Resma de papel A4', 'Papelaria', 'Resma', 0),
                                          ('CAN-AZ', 'Caneta azul', 'Papelaria', 'Unidade', 50),
                                          ('GRA-01', 'Grampeador', 'Escritório', 'Unidade', 5)]:
            Material.objects.get_or_create(codigo=cod, defaults={
                'nome': nome, 'categoria': cat, 'unidade': un, 'saldo': saldo})

        self.stdout.write(self.style.SUCCESS('Dados fictícios carregados.'))
