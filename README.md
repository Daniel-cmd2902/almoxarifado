# Sistema de Almoxarifado - IFPI Campus Pedro II

Atividade prática do 3º ano (laboratório). Tecnologias: Python, Django, Django ORM e SQLite.

## Integrantes
- Felipe
- Daniel
- João Emanoel

## Instalação e execução

    python -m venv venv
    venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py carregar_dados
    python manage.py runserver

Acesse http://127.0.0.1:8000/

## Contas fictícias

Criadas pelo comando `python manage.py carregar_dados`.

| Perfil | Usuário | Senha |
|---|---|---|
| Gerência | gerente | Gerente@2026 |
| Solicitante 1 | solicitante1 | Solic@2026 |
| Solicitante 2 | solicitante2 | Solic@2026 |
| Solicitante 3 | usuario | Usuario@2026 |

O solicitante só consegue pedir materiais que tenham saldo em estoque, e no máximo a quantidade disponível.

## Rotas por perfil

- Todos os logados: `/` (catálogo com busca)
- Solicitante: `/pedidos/novo/`, `/pedidos/meus/`
- Gerência: `/gerencia/pedidos/`, `/gerencia/entradas/nova/`, `/gerencia/materiais/`, `/gerencia/solicitantes/`, `/gerencia/movimentacoes/`, `/admin/`
- Solicitante que abre rota da gerência recebe "Acesso negado" (403).

## Como reproduzir os testes (demonstração)

1. Gerente: Entradas, resma de papel A4, quantidade 1.
2. solicitante1 e solicitante2: cada um envia um pedido de 1 resma. Cada um vê só o seu; o saldo continua 1.
3. Gerente: Pedidos, atender o primeiro. Saldo vai a 0; o Histórico mostra solicitante, setor e gerente.
4. Gerente: tentar atender o segundo. Aparece saldo insuficiente e o pedido continua pendente.
5. Gerente: nova entrada de 1 unidade e atender o segundo pedido.
6. Como solicitante, abrir /gerencia/pedidos/ direto: Acesso negado.

## Teste com outra equipe

- Dificuldade observada: (preencher depois do teste)
- Ajuste realizado: (preencher depois do teste)

## Ambiente e testes

Testado com Python 3.13/3.14 e Django 6.1.3.

Testes automáticos: `python manage.py test`

## Publicação no Render

Seguimos a apostila. No Render:

- Root Directory: vazio
- Variável SECRET_KEY: gerada no botão Generate
- Build Command: `pip install -r requirements.txt && python manage.py collectstatic --noinput`
- Start Command: `python manage.py migrate && python manage.py carregar_dados && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`

Colocamos o `carregar_dados` no Start Command porque o banco do Render começa vazio e sem ele não dá pra fazer login.
