from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password

from .models import Material, Pedido, Setor


class PedidoForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = ['material', 'quantidade', 'justificativa']
        widgets = {'quantidade': forms.NumberInput(attrs={'min': 1}),
                   'justificativa': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # so mostra o que tem no estoque
        self.fields['material'].queryset = Material.objects.filter(saldo__gt=0)
        self.fields['material'].label_from_instance = lambda m: f'{m.nome} (tem {m.saldo})'

    def clean(self):
        dados = super().clean()
        material = dados.get('material')
        qtd = dados.get('quantidade')
        if material and qtd and qtd > material.saldo:
            self.add_error('quantidade', f'So tem {material.saldo} no estoque.')
        return dados


class EntradaForm(forms.Form):
    material = forms.ModelChoiceField(queryset=Material.objects.all())
    quantidade = forms.IntegerField(min_value=1, widget=forms.NumberInput(attrs={'min': 1}),
                                    error_messages={'min_value': 'A quantidade deve ser maior que zero.'})


class MaterialForm(forms.ModelForm):
    class Meta:
        model = Material
        fields = ['codigo', 'nome', 'categoria', 'unidade']


class SolicitanteForm(forms.Form):
    first_name = forms.CharField(label='Nome', max_length=100)
    last_name = forms.CharField(label='Sobrenome', max_length=100)
    username = forms.CharField(label='Usuário', max_length=150)
    password = forms.CharField(label='Senha', widget=forms.PasswordInput)
    setor = forms.ModelChoiceField(queryset=Setor.objects.all(), label='Setor de lotação')

    def clean_username(self):
        u = self.cleaned_data['username']
        if User.objects.filter(username__iexact=u).exists():
            raise forms.ValidationError('Este usuário já existe.')
        return u

    def clean_password(self):
        senha = self.cleaned_data['password']
        validate_password(senha)
        return senha
