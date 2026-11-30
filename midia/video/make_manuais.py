"""Manuais em vídeo do LicitaOne (aba Manuais do sistema): um vídeo curto por assunto.

Usa a montagem do make_video.py (voz neural, legendas, destaque sincronizado com a fala e trilha)
com mais compressão, para servir os vídeos pelo próprio sistema.

Uso (no container do vídeo, depois do capture_manuais.py):
    python3 make_manuais.py                 # todos
    python3 make_manuais.py propostas       # só um
Saída: out/manuais/<id>.mp4, <id>.jpg (capa) e manuais.json (seção, título, descrição, duração).
"""

import asyncio
import json
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

import make_video as mv

mv.SHOTS = Path("work/manuais")
mv.CRF = 27
mv.AUDIO_BITRATE = "96k"
OUT = Path("out/manuais")
OUT.mkdir(parents=True, exist_ok=True)

INICIO, CADASTROS, FUNCIONALIDADES = "Comece por aqui", "Cadastros", "Funcionalidades"

# id, seção, título, descrição curta (aparece na aba Manuais), cenas:
#   (imagem, rótulo no canto, narração, [(trecho exato da fala, alvo destacado)])
# Os alvos de cada imagem estão em work/manuais/boxes.json (SHOTS do capture_manuais.py).
MANUAIS = [
    (
        "boas-vindas",
        INICIO,
        "Boas-vindas ao LicitaOne",
        "Como entrar, o painel, o menu e onde fica cada coisa.",
        [
            (
                "login",
                "Entrar",
                "Boas-vindas ao LicitaOne, o sistema da Shema para acompanhar cada licitação, "
                "da disputa até o último pedido do contrato. Para entrar, digite o seu e-mail e a "
                "sua senha e clique em Entrar. Quem cria o seu acesso é o administrador.",
                [("seu e-mail", "email"), ("sua senha", "senha"), ("clique em Entrar", "entrar")],
            ),
            (
                "painel",
                "Painel",
                "A primeira tela é o Painel. No topo ficam os números da carteira: valor em "
                "carteira, saldo a pedir, tarefas atrasadas e atas vencendo. Logo abaixo, a faixa "
                "amarela mostra o que precisa de atenção, como contratos assinados há mais de "
                "trinta dias sem pedido. E em Carteira por situação você vê quantas licitações "
                "estão em cada etapa.",
                [
                    ("números da carteira", "kpis"),
                    ("a faixa amarela", "atencao"),
                    ("Carteira por situação", "carteira"),
                ],
            ),
            (
                "painel",
                "Barra de cima",
                "Na barra de cima, a busca encontra qualquer licitação por órgão, município, "
                "UASG ou pregão. O botão Nova licitação cadastra uma licitação de qualquer tela. "
                "E o botão Perguntar abre o assistente, que responde perguntas sobre a carteira.",
                [
                    ("a busca encontra", "busca"),
                    ("botão Nova licitação", "nova"),
                    ("botão Perguntar", "perguntar"),
                ],
            ),
            (
                "painel_menu",
                "O menu",
                "O menu à esquerda é dividido em grupos. Em Contratos ficam as licitações, os "
                "órgãos e as atas. Em Comercial, os quadros, as negociações, as propostas, os "
                "fornecedores, as tarefas e os alertas. Em Dados, os relatórios e a importação de "
                "planilhas. Lá embaixo fica o seu usuário, com o botão para trocar a senha e o "
                "botão de sair. E sempre que tiver dúvida, volte aqui nos Manuais.",
                [
                    ("Em Contratos", "contratos"),
                    ("Em Comercial", "comercial"),
                    ("Em Dados", "dados"),
                    ("o seu usuário", "usuario"),
                    ("aqui nos Manuais", "manuais"),
                ],
            ),
        ],
    ),
    (
        "cadastro-licitacao",
        CADASTROS,
        "Cadastrar uma licitação",
        "Nova licitação, situação, órgão, valores e responsável.",
        [
            (
                "licitacoes",
                "Licitações",
                "Para cadastrar uma licitação, abra Licitações e clique em Nova licitação. O botão "
                "também fica na barra de cima, em qualquer tela.",
                [("clique em Nova licitação", "nova")],
            ),
            (
                "nova_licitacao",
                "Nova licitação",
                "Primeiro escolha a situação: Em disputa, quando a sessão ainda vai acontecer, ou "
                "Vencida, quando a Shema já ganhou e falta o contrato. Depois informe a data, e no "
                "campo Órgão comece a digitar o nome ou o município e escolha na lista. Se o órgão "
                "ainda não existe, dá para cadastrar ali mesmo.",
                [("escolha a situação", "formulario"), ("no campo Órgão", "orgao")],
            ),
            (
                "nova_licitacao",
                "Dados da licitação",
                "Preencha a modalidade, a UASG, o número do pregão, o portal, o objeto, o tipo de "
                "material, o valor total e o responsável. O responsável é quem cuida da licitação "
                "e recebe as tarefas e os avisos dela. No fim, clique em Cadastrar licitação.",
                [("Preencha a modalidade", "formulario"), ("clique em Cadastrar licitação", "salvar")],
            ),
            (
                "licitacoes",
                "Onde ela aparece",
                "A licitação entra na aba da situação escolhida. Cada aba mostra quantas "
                "licitações tem e a soma dos valores. Pronto: agora é só acompanhar, como "
                "mostramos no manual Acompanhar uma licitação.",
                [("Cada aba", "abas"), ("a soma dos valores", "total")],
            ),
        ],
    ),
    (
        "cadastro-orgaos",
        CADASTROS,
        "Órgãos e contatos",
        "Cadastrar prefeituras e secretarias e guardar os contatos de cada uma.",
        [
            (
                "orgaos",
                "Órgãos",
                "Em Órgãos ficam as prefeituras, secretarias, batalhões e institutos com quem a "
                "Shema vende. Use a busca por nome ou município. Em Ver licitações, você abre "
                "todas as licitações daquele órgão.",
                [("Use a busca", "busca"), ("Ver licitações", "ver")],
            ),
            (
                "novo_orgao",
                "Novo órgão",
                "Para cadastrar, clique em Novo órgão. Informe o nome, a esfera, o município, a "
                "UF e, se tiver, a UASG padrão e o CNPJ. Clique em Salvar.",
                [("Informe o nome", "formulario")],
            ),
            (
                "editar_orgao",
                "Contatos",
                "Clicando num órgão da lista, você edita os dados e cadastra os contatos: nome, "
                "cargo, e-mail e telefone de quem fala pelo órgão. Esses contatos são usados nos "
                "rascunhos de e-mail e no follow-up, então vale manter atualizado.",
                [("cadastra os contatos", "contatos")],
            ),
        ],
    ),
    (
        "cadastro-fornecedores",
        CADASTROS,
        "Fornecedores, produtos e nichos",
        "Cadastro de fornecedores, produtos por nicho e o menor preço de custo.",
        [
            (
                "produtos",
                "Produtos",
                "Em Fornecedores e produtos, a primeira aba lista os produtos com o menor preço "
                "de custo entre os fornecedores. Quando a cotação tem mais de noventa dias, o "
                "sistema avisa que a cotação está antiga. Dá para filtrar por nicho, e o botão "
                "Novo produto cadastra um produto.",
                [
                    ("menor preço de custo", "preco"),
                    ("cotação está antiga", "antiga"),
                    ("filtrar por nicho", "nicho"),
                    ("Novo produto", "novo"),
                ],
            ),
            (
                "produto",
                "Ficha do produto",
                "Na ficha do produto você informa o nome, o nicho, a unidade, a marca e o código "
                "CATMAT. Embaixo, em Preços dos fornecedores, cadastre o preço de custo de cada "
                "fornecedor, com a data da cotação, o prazo e o pedido mínimo. Tudo é salvo "
                "sozinho enquanto você digita.",
                [("informa o nome", "dados"), ("Preços dos fornecedores", "precos")],
            ),
            (
                "fornecedores",
                "Fornecedores",
                "Na aba Fornecedores ficam as empresas de quem a Shema compra, com CNPJ, cidade "
                "e os nichos de cada uma. Clique em Novo fornecedor para cadastrar.",
                [("as empresas de quem a Shema compra", "tabela"), ("Novo fornecedor", "novo")],
            ),
            (
                "nichos",
                "Nichos",
                "E na aba Nichos você organiza os ramos em que a Shema compra e vende, como "
                "gráfica, informática e limpeza. Um nicho que não é mais usado pode ser "
                "arquivado, sem perder o histórico.",
                [("organiza os ramos", "lista")],
            ),
        ],
    ),
    (
        "cadastro-usuarios",
        CADASTROS,
        "Usuários e acessos",
        "Criar acessos, perfis de permissão e troca de senha.",
        [
            (
                "usuarios",
                "Usuários",
                "Em Usuários, que só o administrador vê, ficam todas as pessoas que acessam o "
                "LicitaOne, com o perfil, a situação e o último acesso. Para dar acesso a alguém, "
                "clique em Novo usuário.",
                [("todas as pessoas", "tabela"), ("Novo usuário", "novo")],
            ),
            (
                "novo_usuario",
                "Perfis",
                "Informe o nome, o e-mail, o perfil e uma senha inicial. Existem três perfis: "
                "Administrador, que faz tudo; Comercial, que cadastra e altera as próprias "
                "licitações; e Leitura, que só consulta. Passe a senha inicial à pessoa por um "
                "canal seguro.",
                [("o perfil", "perfil")],
            ),
            (
                "usuarios",
                "Senhas",
                "Se alguém esquecer a senha, o administrador usa Definir senha na linha da pessoa.",
                [("Definir senha", "senha")],
            ),
            (
                "minha_senha",
                "Minha senha",
                "E cada pessoa troca a própria senha no botão de engrenagem, ao lado do nome, "
                "lá embaixo no menu.",
                [("botão de engrenagem", "botao")],
            ),
        ],
    ),
    (
        "acompanhar-licitacao",
        FUNCIONALIDADES,
        "Acompanhar uma licitação",
        "Abas da lista, filtros, ficha da licitação, mudança de etapa e histórico.",
        [
            (
                "licitacoes",
                "Abas",
                "A tela de Licitações tem uma aba para cada etapa: em disputa, vencidas, "
                "contratos assinados, em andamento, encerrados e perdidas. Use a busca e o botão "
                "Filtros para achar o que precisa.",
                [("uma aba para cada etapa", "abas"), ("botão Filtros", "filtros")],
            ),
            (
                "licitacoes_filtros",
                "Filtros",
                "Os filtros separam por responsável, tipo de material e UF. Eles ficam no "
                "endereço da página, então dá para salvar nos favoritos ou mandar o link para "
                "alguém.",
                [("Os filtros", "filtros")],
            ),
            (
                "licitacao_vencida",
                "Ficha da licitação",
                "Clicando numa licitação, você abre a ficha dela. No topo ficam o órgão, a "
                "situação e o valor. Os botões mostram as próximas etapas possíveis: aqui, como "
                "ela está vencida, o próximo passo é Registrar contrato. O sistema confere cada "
                "mudança e guarda tudo no histórico.",
                [("No topo", "cabecalho"), ("Registrar contrato", "registrar")],
            ),
            (
                "licitacao_vencida",
                "Resumo",
                "As abas organizam a licitação: resumo, itens e pedidos, documentos, histórico, "
                "tarefas e negociação. No resumo, o Ciclo de vida mostra as datas de cada etapa, "
                "da vitória ao encerramento.",
                [("As abas", "abas"), ("o Ciclo de vida", "ciclo")],
            ),
            (
                "licitacao_historico",
                "Histórico",
                "Na aba Histórico fica tudo o que aconteceu: quem cadastrou, quem mudou a etapa e "
                "os contatos com o órgão. Sempre que falar com o órgão, clique em Registrar "
                "contato.",
                [("tudo o que aconteceu", "historico"), ("Registrar contato", "contato")],
            ),
            (
                "registrar_contato",
                "Registrar contato",
                "Escolha o canal e a data, a situação e o que foi conversado. Marcando Criar "
                "tarefa, a próxima ação já fica agendada para o responsável.",
                [("Escolha o canal", "formulario")],
            ),
        ],
    ),
    (
        "contratos-pedidos",
        FUNCIONALIDADES,
        "Contrato, itens e pedidos",
        "Itens do contrato, pedidos, saldo a pedir e importação da planilha.",
        [
            (
                "itens_pedidos",
                "Itens e pedidos",
                "Depois do contrato assinado, tudo acontece na aba Itens e pedidos. No alto, o "
                "valor do contrato, quanto já foi pedido e quanto falta pedir. Em cada contrato, "
                "a barra mostra o andamento do saldo, e a tabela mostra cada item com a "
                "quantidade contratada, o que já foi pedido e o que falta.",
                [("No alto", "contrato"), ("a barra mostra", "saldo"), ("a tabela mostra", "itens")],
            ),
            (
                "registrar_pedido",
                "Registrar pedido",
                "Quando o órgão fizer um pedido, clique em Registrar pedido. Informe a data, o "
                "número do empenho ou da ordem de compra e a quantidade de cada item. O total é "
                "calculado na hora e o saldo do contrato é atualizado.",
                [("Informe a data", "formulario")],
            ),
            (
                "importar_planilha",
                "Importar planilha",
                "Se os itens e os pedidos já estão na planilha de controle, use Importar "
                "planilha. Envie o arquivo do Excel ou CSV, confira as colunas, veja a prévia com "
                "os erros de cada linha e importe. Importar de novo a mesma planilha não duplica "
                "nada.",
                [("Envie o arquivo", "formulario")],
            ),
            (
                "importacao",
                "Importação",
                "O mesmo assistente fica no menu Importação: escolha o contrato na lista e clique "
                "em Importar.",
                [("escolha o contrato", "lista")],
            ),
        ],
    ),
    (
        "atas-caronas",
        FUNCIONALIDADES,
        "Atas e caronas",
        "Atas de registro de preços, caronas, municípios sem ata e kit de carona.",
        [
            (
                "atas",
                "Atas",
                "A ata de registro de preços vale mesmo depois do contrato encerrado e pode virar "
                "carona em outro órgão. Em Atas, a aba Oportunidades mostra as atas vigentes, da "
                "que vence primeiro para a última, com o valor registrado e quanto já foi usado "
                "em caronas.",
                [("a aba Oportunidades", "abas"), ("vence primeiro", "vence")],
            ),
            (
                "atas",
                "Oferecer carona",
                "O botão Oferecer carona cria uma negociação no funil para vender a ata a outro "
                "órgão.",
                [("Oferecer carona", "carona")],
            ),
            (
                "licitacao_ata",
                "Ata na licitação",
                "Na ficha da licitação, aba Documentos, fica a ata com a vigência, os itens "
                "registrados e o quanto cada item ainda aceita de carona. Quando um órgão aderir, "
                "clique em Registrar carona.",
                [("fica a ata", "ata"), ("Registrar carona", "carona")],
            ),
            (
                "registrar_carona",
                "Registrar carona",
                "Escolha o órgão que aderiu, a data e a quantidade de cada item. O sistema mostra "
                "os limites, mas não afirma regra jurídica: quem confere é você.",
                [("Escolha o órgão", "formulario")],
            ),
            (
                "licitacao_documentos",
                "Documentos",
                "Mais abaixo ficam os documentos da licitação, como a ata, o contrato, os "
                "empenhos e os atestados. Cada arquivo guarda as versões anteriores.",
                [("os documentos da licitação", "documentos")],
            ),
            (
                "municipios",
                "Municípios sem ata",
                "Na aba Municípios sem ata, aparecem as prefeituras onde a Shema ainda não tem "
                "ata nem carona: são as candidatas a receber uma das atas vigentes.",
                [("as prefeituras", "tabela")],
            ),
            (
                "kit_carona",
                "Kit de carona",
                "E o Kit de carona prepara tudo para um município: quanto ele pode pedir de cada "
                "item, a carta de apresentação, o ofício de solicitação e o ofício de anuência, "
                "para baixar em Word.",
                [("quanto ele pode pedir", "kit")],
            ),
        ],
    ),
    (
        "negociacoes-quadros",
        FUNCIONALIDADES,
        "Negociações e quadros",
        "Funil de vendas em Kanban, etapas, tarefas e quadros livres da equipe.",
        [
            (
                "negociacoes",
                "Negociações",
                "Em Negociações fica o funil de vendas, em colunas por etapa, com a soma de cada "
                "coluna. Para avançar uma negociação, arraste o cartão para a coluna seguinte.",
                [("o funil de vendas", "quadro"), ("arraste o cartão", "cartao")],
            ),
            (
                "negociacoes",
                "Ferramentas",
                "Os filtros mostram só as suas negociações ou um status. Você pode trocar o "
                "Kanban pela lista, mudar as etapas do funil, e criar uma negociação em Nova "
                "negociação.",
                [
                    ("Os filtros", "filtros"),
                    ("pela lista", "visao"),
                    ("mudar as etapas", "etapas"),
                    ("Nova negociação", "nova"),
                ],
            ),
            (
                "negociacao",
                "Negociação",
                "Clicando no cartão, você edita o título, o órgão, a licitação de origem, o "
                "valor, a prioridade, o responsável, a etapa e as observações.",
                [("edita o título", "formulario")],
            ),
            (
                "quadros",
                "Quadros",
                "Já os Quadros são livres, para organizar o trabalho da equipe do seu jeito. "
                "Crie colunas, como os meses ou as fases, e adicione os cartões. Cada quadro "
                "fica numa aba, e dá para criar quantos quiser.",
                [("Crie colunas", "colunas"), ("numa aba", "abas")],
            ),
        ],
    ),
    (
        "propostas",
        FUNCIONALIDADES,
        "Propostas de preços",
        "Criar, preencher e baixar a proposta em PDF no papel timbrado.",
        [
            (
                "propostas",
                "Propostas",
                "Em Propostas ficam as propostas de preços da Shema. Clique em Nova proposta: o "
                "sistema já cria o número, que não muda mais.",
                [("as propostas de preços", "lista"), ("Nova proposta", "nova")],
            ),
            (
                "proposta",
                "Cliente e itens",
                "Preencha os dados do cliente, escolha se a proposta é de produto ou de serviço "
                "e adicione os itens com descrição, unidade, marca, quantidade e valor unitário. "
                "O valor total aparece no resumo, também por extenso. Tudo é salvo sozinho "
                "enquanto você digita.",
                [
                    ("dados do cliente", "cliente"),
                    ("produto ou de serviço", "tipo"),
                    ("adicione os itens", "itens"),
                    ("no resumo", "resumo"),
                ],
            ),
            (
                "proposta_baixo",
                "Condições",
                "Mais abaixo vão as condições: validade, data, forma de pagamento e prazo de "
                "entrega. E o responsável pela proposta, com nome, cargo e CPF.",
                [("as condições", "condicoes"), ("o responsável pela proposta", "assinatura")],
            ),
            (
                "proposta",
                "PDF",
                "Com tudo preenchido, clique em Baixar PDF: a proposta sai no papel timbrado da "
                "Shema, pronta para assinar. Para fazer outra parecida, use Duplicar.",
                [("Baixar PDF", "pdf"), ("Duplicar", "duplicar")],
            ),
        ],
    ),
    (
        "tarefas-alertas",
        FUNCIONALIDADES,
        "Tarefas e alertas",
        "Tarefas da equipe, alertas automáticos e rascunhos de e-mail ao órgão.",
        [
            (
                "tarefas",
                "Tarefas",
                "Em Tarefas ficam as pendências da equipe, com data, responsável e a negociação "
                "ou licitação de cada uma. As abas separam as abertas, as atrasadas e as "
                "concluídas, e o botão Minhas tarefas mostra só as suas.",
                [
                    ("as pendências da equipe", "tabela"),
                    ("As abas", "abas"),
                    ("Minhas tarefas", "minhas"),
                ],
            ),
            (
                "tarefas",
                "Concluir",
                "Para concluir várias de uma vez, marque as caixas e conclua em massa. Para criar "
                "uma tarefa, clique em Nova tarefa.",
                [("marque as caixas", "check"), ("Nova tarefa", "nova")],
            ),
            (
                "nova_tarefa",
                "Nova tarefa",
                "Informe o que fazer, a data e a hora, o responsável e, se quiser, ligue a tarefa "
                "a uma negociação ou licitação.",
                [("Informe o que fazer", "formulario")],
            ),
            (
                "alertas",
                "Alertas",
                "Todo dia, às sete da manhã, o LicitaOne verifica três situações: contrato "
                "assinado há trinta dias sem pedido, ata perto de vencer e licitação vencida sem "
                "contrato. Cada alerta vira uma tarefa para o responsável, que também recebe um "
                "aviso por e-mail.",
                [("verifica três situações", "regras"), ("Cada alerta", "lista")],
            ),
            (
                "tarefa_rascunho",
                "Rascunho de e-mail",
                "A tarefa criada por alerta já vem com um rascunho de e-mail ao órgão. Revise, "
                "copie o texto ou abra no seu e-mail. O LicitaOne nunca envia nada sozinho.",
                [("rascunho de e-mail ao órgão", "rascunho")],
            ),
        ],
    ),
    (
        "relatorios",
        FUNCIONALIDADES,
        "Relatórios",
        "Pedidos, contratos, licitações vencidas e caronas por mês, órgão e município.",
        [
            (
                "relatorios",
                "Relatórios",
                "Em Relatórios você acompanha os números do ano. As abas trazem os pedidos "
                "recebidos, os contratos assinados, as licitações vencidas e as caronas. Escolha "
                "o ano, a UF e a esfera nos filtros.",
                [("As abas", "abas"), ("nos filtros", "filtros")],
            ),
            (
                "relatorios",
                "Mês a mês",
                "No alto ficam o total do ano, a média por mês e o melhor mês. O gráfico compara "
                "cada mês com o ano anterior.",
                [("o total do ano", "resumo"), ("O gráfico", "grafico")],
            ),
            (
                "relatorios_baixo",
                "Órgãos e municípios",
                "Mais abaixo, você vê os órgãos que mais compraram e os municípios, além da "
                "divisão por UF e por tipo de contrato.",
                [("os órgãos que mais compraram", "orgaos"), ("os municípios", "municipios")],
            ),
            (
                "relatorios",
                "PDF",
                "E para levar para uma reunião, clique em Baixar PDF.",
                [("Baixar PDF", "pdf")],
            ),
        ],
    ),
    (
        "inteligencia-artificial",
        FUNCIONALIDADES,
        "Recursos com IA",
        "Perguntar ao LicitaOne, follow-up, leitura de pedidos e kit de carona.",
        [
            (
                "perguntar",
                "Perguntar",
                "O LicitaOne tem recursos de inteligência artificial que adiantam o trabalho. No "
                "botão Perguntar, você faz perguntas em português sobre a carteira, como quais "
                "contratos têm mais saldo e não pedem há sessenta dias. O assistente só consulta "
                "os dados, não altera nada.",
                [("faz perguntas em português", "campo")],
            ),
            (
                "registrar_pedido",
                "Pedido com IA",
                "Ao registrar um pedido, use Preencher com IA: envie o ofício, a ordem de compra "
                "ou a foto do papel, ou cole a mensagem do órgão. A IA preenche as quantidades e "
                "avisa o que passa do saldo. Você confere antes de salvar.",
                [("Preencher com IA", "formulario")],
            ),
            (
                "tarefa_rascunho",
                "Follow-up",
                "Em Escrever com IA, a IA escreve o follow-up por e-mail ou WhatsApp, citando o "
                "contrato, o saldo e os últimos contatos.",
                [("Escrever com IA", "ia")],
            ),
            (
                "registrar_contato",
                "Resposta do órgão",
                "Ao registrar um contato, cole a resposta do órgão e clique em Entender com IA: "
                "ela preenche a situação, o resumo e sugere a próxima tarefa.",
                [("Entender com IA", "formulario")],
            ),
            (
                "kit_carona",
                "Kit de carona",
                "E no Kit de carona, Gerar com IA escreve a carta de apresentação para o "
                "município. Em tudo isso, a IA só sugere: quem revisa e decide é você.",
                [("Gerar com IA", "kit")],
            ),
        ],
    ),
]

CARD = (
    '<p style="font-size:34px;letter-spacing:.08em;text-transform:uppercase;opacity:.8;'
    'margin:56px 0 0">{section} · manual {n} de {total}</p><h1 style="margin-top:16px">{title}</h1>'
    "<p>{desc}</p>"
)


def render_card(manual_id: str, n: int, section: str, title: str, desc: str) -> None:
    body = CARD.format(section=section, n=n, total=len(MANUAIS), title=title, desc=desc)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        page.set_content(mv.CARD_HTML.replace("{body}", body))
        page.screenshot(path=str(mv.WORK / "cards" / f"{manual_id}.png"))
        browser.close()


def build(n: int, manual: tuple) -> dict:
    manual_id, section, title, desc, scenes = manual
    render_card(manual_id, n, section, title, desc)
    intro = (f"intro-{manual_id}", f"card:{manual_id}", "", f"Manual {n}: {title}.", [])
    full = [intro] + [
        (f"{manual_id}-{i:02d}", image, label, text, highlights)
        for i, (image, label, text, highlights) in enumerate(scenes, 1)
    ]
    boxes = json.loads((mv.SHOTS / "boxes.json").read_text(encoding="utf-8"))
    parts, total = [], 0.0
    for i, scene in enumerate(full):
        words = asyncio.run(mv.speak(scene[0], scene[3]))
        path, seconds, _ = mv.render_scene(i, scene, words, boxes)
        parts.append(path)
        total += seconds
    listing = mv.WORK / "scenes" / f"lista-{manual_id}.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
    video = OUT / f"{manual_id}.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
            "-i", str(listing), "-c", "copy", "-movflags", "+faststart", str(video),
        ],
        check=True,
    )
    mv.add_music(video, seed=n)  # cada manual com uma variação do arpejo
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(mv.WORK / "cards" / f"{manual_id}.png"),
            "-vf", "scale=640:-1", "-q:v", "4", str(OUT / f"{manual_id}.jpg"),
        ],
        check=True,
    )
    size = video.stat().st_size / 1_048_576
    print(f"{manual_id}: {total:.0f}s, {size:.1f} MB")
    return {
        "id": manual_id, "section": section, "title": title, "description": desc,
        "seconds": round(total),
    }


def main() -> None:
    only = set(sys.argv[1:])
    index_path = OUT / "manuais.json"
    index = {m["id"]: m for m in json.loads(index_path.read_text())} if index_path.exists() else {}
    for n, manual in enumerate(MANUAIS, 1):
        if only and manual[0] not in only:
            continue
        index[manual[0]] = build(n, manual)
    ordered = [index[m[0]] for m in MANUAIS if m[0] in index]
    index_path.write_text(json.dumps(ordered, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
