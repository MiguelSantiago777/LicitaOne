"""Dados extras para os manuais, criados pela própria tela (o seed não traz propostas).

Uso (no container do vídeo, uma vez, contra a pilha de vídeo): SHEMA_ADMIN_PASSWORD=... python3 seed_manuais.py
Nomes, CNPJ e CPF são fictícios (CNPJ e CPF de teste, com dígito verificador válido).
"""

import os

from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:24200")
HOST_IP = "host.docker.internal"

ITEMS = [
    ("Papel A4 75 g, resma com 500 folhas", "resma", "Chamex", "400", "27,90"),
    ("Caneta esferográfica azul, caixa com 50", "cx", "BIC", "60", "52,00"),
    ("Toner compatível HP 85A", "un", "Premium", "40", "96,50"),
]

BOARD = [
    ("Novembro", ["Renovar certidões negativas", "Visitar a Prefeitura de Mesquita"]),
    ("Dezembro", ["Proposta de material escolar 2027", "Revisar atas que vencem em janeiro"]),
    ("Aguardando contrato", ["Brigada Paraquedista · PE 012/2026"]),
]

with sync_playwright() as p:
    browser = p.chromium.launch(args=[f"--host-resolver-rules=MAP localhost {HOST_IP}"])
    page = browser.new_page(viewport={"width": 1600, "height": 900}, locale="pt-BR")
    page.goto(BASE + "/login")
    page.get_by_label("E-mail").fill(os.environ.get("SHEMA_ADMIN_EMAIL", "admin@shema.local"))
    page.get_by_label("Senha").fill(os.environ["SHEMA_ADMIN_PASSWORD"])
    page.get_by_role("button", name="Entrar").click()
    page.wait_for_url("**/painel")
    page.goto(BASE + "/propostas")
    page.wait_for_load_state("networkidle")
    if page.locator("main tbody tr a").count():
        page.locator("main tbody tr a").first.click()
        page.wait_for_url("**/propostas/*")
        page.wait_for_load_state("networkidle")
        if not page.locator("#t-validity").input_value():
            page.fill("#t-validity", "60")
            page.locator("#t-validity").blur()
            page.wait_for_timeout(3000)
        print("proposta já existe (validade conferida)")
    else:
        page.get_by_role("button", name="Nova proposta").first.click()
        page.wait_for_url("**/propostas/*")
        page.wait_for_load_state("networkidle")
        page.fill("#c-name", "Prefeitura Municipal de Mesquita")
        page.fill("#c-cnpj", "11.222.333/0001-81")
        page.fill("#c-phones", "(21) 2222-0000")
        page.fill("#c-address", "Rua Arthur de Oliveira Vecchi, 120, Centro, Mesquita/RJ")
        page.fill("#c-email", "compras@mesquita.exemplo.gov.br")
        for i, (desc, unit, brand, qty, price) in enumerate(ITEMS, 1):
            if page.get_by_label(f"Descrição do item {i}").count() == 0:
                page.get_by_role("button", name="Adicionar item").click()
            page.get_by_label(f"Descrição do item {i}").fill(desc)
            page.get_by_label(f"Unidade do item {i}").fill(unit)
            page.get_by_label(f"Marca do item {i}").fill(brand)
            page.get_by_label(f"Quantidade do item {i}").fill(qty)
            page.get_by_label(f"Valor unitário do item {i}").fill(price)
        page.fill("#t-validity", "60")
        page.fill("#t-payment", "30 dias após o atesto da nota fiscal")
        page.fill("#t-delivery", "até 10 dias úteis após o recebimento do empenho")
        page.fill("#s-name", "Rafael Souza")
        page.fill("#s-role", "Diretor comercial")
        page.fill("#s-cpf", "529.982.247-25")
        page.locator("#s-cpf").blur()
        page.wait_for_timeout(3000)  # salvamento automático
        page.wait_for_load_state("networkidle")
        print("proposta criada:", page.url)

    # Alertas: roda a verificação uma vez (cria as tarefas com rascunho de e-mail ao órgão)
    page.goto(BASE + "/alertas")
    page.wait_for_load_state("networkidle")
    if page.get_by_text("Nenhum alerta gerado").count():
        page.get_by_role("button", name="Verificar agora").click()
        page.wait_for_timeout(5000)
        print("alertas verificados")

    # Quadro "Organização mensal": colunas e cards
    page.goto(BASE + "/quadros")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(600)
    for column, cards in BOARD:
        section = page.locator(f"section.column[aria-label='{column}']")
        if section.count() == 0:
            if page.get_by_placeholder("Ex.: Novembro, A fazer, Aguardando contrato").count() == 0:
                page.get_by_role("button", name="Nova coluna").click()
            page.get_by_placeholder("Ex.: Novembro, A fazer, Aguardando contrato").fill(column)
            page.get_by_role("button", name="Criar coluna").click()
            page.wait_for_timeout(700)
        for card in cards:
            if section.get_by_text(card).count():
                continue
            field = page.get_by_label(f"Novo card em {column}")
            if field.count() == 0:
                section.get_by_role("button", name="Adicionar card").click()
            field.fill(card)
            section.get_by_role("button", name="Adicionar", exact=True).click()
            page.wait_for_timeout(600)
        page.keyboard.press("Escape")
    print("quadro preenchido")
    browser.close()
