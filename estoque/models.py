from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

User = settings.AUTH_USER_MODEL


class Setor(models.Model):
    nome = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name_plural = "setores"
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Perfil(models.Model):
    """Estende o usuário do Django com o setor de lotação."""
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name="perfil")
    setor = models.ForeignKey(Setor, on_delete=models.PROTECT)

    def __str__(self):
        return f"{self.usuario.get_full_name() or self.usuario.username} ({self.setor})"


class Material(models.Model):
    codigo = models.CharField("código", max_length=20, unique=True)
    nome = models.CharField(max_length=120)
    categoria = models.CharField(max_length=60)
    unidade = models.CharField("unidade de medida", max_length=20)
    saldo = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["nome"]

    @property
    def disponivel(self):
        return self.saldo > 0

    def __str__(self):
        return f"{self.codigo} - {self.nome}"


class Pedido(models.Model):
    PENDENTE, ATENDIDO, RECUSADO = "P", "A", "R"
    STATUS = [(PENDENTE, "Pendente"), (ATENDIDO, "Atendido"), (RECUSADO, "Recusado")]

    material = models.ForeignKey(Material, on_delete=models.PROTECT)
    quantidade = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    justificativa = models.TextField()
    solicitante = models.ForeignKey(User, on_delete=models.PROTECT, related_name="pedidos")
    setor = models.ForeignKey(Setor, on_delete=models.PROTECT)
    data = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=1, choices=STATUS, default=PENDENTE)
    decidido_por = models.ForeignKey(User, null=True, blank=True,
                                     on_delete=models.PROTECT, related_name="decisoes")
    decidido_em = models.DateTimeField(null=True, blank=True)
    motivo_recusa = models.TextField(blank=True)

    class Meta:
        ordering = ["-data"]

    def __str__(self):
        return f"Pedido #{self.pk} - {self.material.nome} x{self.quantidade}"


class Movimentacao(models.Model):
    """Histórico de entradas e saídas."""
    ENTRADA, SAIDA = "E", "S"
    TIPOS = [(ENTRADA, "Entrada"), (SAIDA, "Saída")]

    material = models.ForeignKey(Material, on_delete=models.PROTECT, related_name="movimentacoes")
    tipo = models.CharField(max_length=1, choices=TIPOS)
    quantidade = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    data = models.DateTimeField(auto_now_add=True)
    responsavel = models.ForeignKey(User, on_delete=models.PROTECT)
    pedido = models.ForeignKey(Pedido, null=True, blank=True, on_delete=models.PROTECT)

    class Meta:
        verbose_name = "movimentação"
        verbose_name_plural = "movimentações"
        ordering = ["-data"]

    def __str__(self):
        return f"{self.get_tipo_display()} {self.quantidade} - {self.material.nome}"