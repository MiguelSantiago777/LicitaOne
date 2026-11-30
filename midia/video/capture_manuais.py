"""Capturas dos manuais (pilha de vídeo com os dados de exemplo) + posição dos elementos destacados.

Uso (no container do vídeo): SHEMA_ADMIN_PASSWORD=... python3 capture_manuais.py [tela ...]
Saída: work/manuais/<tela>.png e work/manuais/boxes.json

Cada tela: (caminho, passos antes da foto, {alvo: seletores}). Passos:
  ("click", seletor)  ("fill", seletor, texto)  ("scroll", seletor)  ("scrollby", pixels)
  ("wait", ms)  ("hover", seletor)
Os seletores de um alvo vão separados por " || ": vale o primeiro que aparecer na tela.
"""

import json
import os
import sys
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

BASE = os.environ.get("BASE", "http://localhost:24200")
HOST_IP = "host.docker.internal"
SCALE = 1.2  # 1600x900 na tela = 1920x1080 no vídeo
OUT = Path("work/manuais")
OUT.mkdir(parents=True, exist_ok=True)
EMAIL = os.environ.get("SHEMA_ADMIN_EMAIL", "admin@shema.local")
PASSWORD = os.environ["SHEMA_ADMIN_PASSWORD"]

SEFAZ = "/licitacoes/20000000-0000-4000-8000-000000000013"  # contrato em andamento com ata (seed)
DIALOG = "[role=dialog] >> nth=-1"
NAV = "nav.sidebar"


def nav(label: str) -> str:
    return f"nav.sidebar a:has-text('{label}')"


SHOTS: dict[str, tuple[str, list[tuple], dict[str, str]]] = {
    # ---------- Boas-vindas
    "login": ("/login", [], {"email": "input[type=email]", "senha": "input[type=password]",
                             "entrar": "button[type=submit]"}),
    "painel": (
        "/painel",
        [],
        {
            "menu": NAV,
            "kpis": "section.kpis",
            "atencao": "section.attention",
            "carteira": "section.card.span-2 >> nth=0",
            "sessoes": "section.card:has-text('Próximas sessões')",
            "busca": "form.global-search",
            "perguntar": "button.ask-btn",
            "nova": "button.new-btn",
        },
    ),
    "painel_menu": (
        "/painel",
        [],
        {
            "contratos": "nav.sidebar ul.nav-list >> nth=1",
            "comercial": "nav.sidebar ul.nav-list >> nth=2",
            "dados": "nav.sidebar ul.nav-list >> nth=3",
            "manuais": nav("Manuais"),
            "usuario": ".user-row",
        },
    ),
    # ---------- Licitações
    "licitacoes": (
        "/licitacoes?aba=vencidas",
        [],
        {
            "abas": "section.card .tabs",
            "busca": ".toolbar .search, .toolbar input >> nth=0",
            "filtros": "button:has-text('Filtros')",
            "tabela": "section.card table",
            "nova": "main button:has-text('Nova licitação')",
            "total": ".toolbar >> text=/licitaç/",
        },
    ),
    "licitacoes_filtros": (
        "/licitacoes?aba=andamento",
        [("click", "button:has-text('Filtros')"), ("wait", 400)],
        {"filtros": "#filters"},
    ),
    "nova_licitacao": (
        "/licitacoes",
        [("click", "main button:has-text('Nova licitação')"), ("wait", 500)],
        {
            "formulario": DIALOG,
            "orgao": "#tender-form .field >> nth=1",
            "salvar": f"{DIALOG} >> button[type=submit] || {DIALOG} >> button:has-text('Salvar')",
        },
    ),
    "licitacao_vencida": (
        "/licitacoes?aba=vencidas",
        [("click", "tbody tr a >> nth=0"), ("wait", 900)],
        {
            "cabecalho": "header.card.head",
            "acoes": ".head-actions",
            "registrar": ".head-actions button:has-text('Registrar contrato')",
            "abas": ".detail-tabs",
            "ciclo": "section.card:has-text('Ciclo de vida')",
            "responsavel": "section.card:has-text('Responsável')",
        },
    ),
    "licitacao_historico": (
        SEFAZ,
        [("click", "[role=tab]:has-text('Histórico')"), ("wait", 700)],
        {
            "contato": "button:has-text('Registrar contato')",
            "historico": "main section.card >> nth=0",
        },
    ),
    "registrar_contato": (
        SEFAZ,
        [("click", "[role=tab]:has-text('Histórico')"), ("wait", 500),
         ("click", "button:has-text('Registrar contato')"), ("wait", 500)],
        {"formulario": DIALOG},
    ),
    "licitacao_tarefas": (
        SEFAZ,
        [("click", "[role=tab]:has-text('Tarefas')"), ("wait", 700)],
        {"lista": "main app-tender-tasks, main section.card >> nth=0"},
    ),
    # ---------- Contrato, itens e pedidos
    "itens_pedidos": (
        SEFAZ,
        [("click", "[role=tab]:has-text('Itens e pedidos')"), ("wait", 900)],
        {
            "contrato": "section.contract >> nth=0",
            "saldo": "section.contract .balance, section.contract .progress >> nth=0",
            "itens": "section.contract table >> nth=0",
            "pedido": "button:has-text('Registrar pedido')",
            "planilha": "button:has-text('Importar planilha')",
        },
    ),
    "registrar_pedido": (
        SEFAZ,
        [("click", "[role=tab]:has-text('Itens e pedidos')"), ("wait", 700),
         ("click", "button:has-text('Registrar pedido')"), ("wait", 600)],
        {"formulario": DIALOG},
    ),
    "importar_planilha": (
        SEFAZ,
        [("click", "[role=tab]:has-text('Itens e pedidos')"), ("wait", 700),
         ("click", "button:has-text('Importar planilha')"), ("wait", 600)],
        {"formulario": DIALOG},
    ),
    "importacao": ("/importacao", [], {"lista": "section.card.pick", "busca": "section.card.pick input"}),
    # ---------- Atas e caronas
    "atas": (
        "/atas",
        [],
        {
            "abas": ".tabs",
            "card": ".records > * >> nth=0",
            "vence": ".records > * >> nth=0 >> .badge",
            "carona": ".records > * >> nth=0 >> button:has-text('Oferecer carona')",
            "ver": ".records > * >> nth=0 >> button:has-text('Ver ata'), .records > * >> nth=0 >> a:has-text('Ver ata')",
        },
    ),
    "licitacao_ata": (
        f"{SEFAZ}?aba=documentos",
        [("wait", 700)],
        {
            "ata": "app-ata-section",
            "carona": "app-ata-section button:has-text('Registrar carona')",
            "kit": "button:has-text('Kit de carona') >> nth=0",
        },
    ),
    "licitacao_documentos": (
        f"{SEFAZ}?aba=documentos",
        [("wait", 700), ("scroll", "app-documents-section")],
        {"documentos": "app-documents-section"},
    ),
    "registrar_carona": (
        f"{SEFAZ}?aba=documentos",
        [("wait", 600), ("click", "app-ata-section button:has-text('Registrar carona')"), ("wait", 600)],
        {"formulario": DIALOG},
    ),
    "municipios": (
        "/atas?aba=MUNICIPIOS",
        [("wait", 600)],
        {"tabela": "main table, main section.card >> nth=0"},
    ),
    "kit_carona": (
        f"{SEFAZ}?aba=documentos",
        [("wait", 600), ("click", "button:has-text('Kit de carona') >> nth=0"), ("wait", 800),
         ("fill", "#kit-agency input, [role=dialog] input >> nth=0", "Nova Igua"), ("wait", 900),
         ("click", "[role=option] >> nth=0"), ("wait", 1200)],
        {"kit": DIALOG},
    ),
    # ---------- Órgãos
    "orgaos": (
        "/orgaos",
        [],
        {"busca": ".toolbar", "tabela": "main table", "novo": "button:has-text('Novo órgão')",
         "ver": "main table a:has-text('Ver licitações') >> nth=0"},
    ),
    "novo_orgao": (
        "/orgaos",
        [("click", "button:has-text('Novo órgão')"), ("wait", 600)],
        {"formulario": DIALOG},
    ),
    "editar_orgao": (
        "/orgaos?q=SEFAZ",
        [("wait", 600), ("click", "main table tbody tr >> nth=0 >> .entity, main table tbody tr >> nth=0 >> td >> nth=0"), ("wait", 700)],
        {"formulario": DIALOG, "contatos": f"{DIALOG} >> app-agency-contacts"},
    ),
    # ---------- Comercial
    "negociacoes": (
        "/negociacoes",
        [],
        {
            "quadro": ".board",
            "coluna": ".board .column >> nth=0",
            "cartao": ".board .column >> nth=0 >> .deal, .board .column >> nth=0 >> article >> nth=0",
            "nova": "button:has-text('Nova negociação')",
            "visao": ".segmented",
            "etapas": "button:has-text('Etapas')",
            "filtros": ".filters",
        },
    ),
    "negociacao": (
        "/negociacoes",
        [("click", "text=Carona da ata SEFAZ · material gráfico"), ("wait", 600)],
        {"formulario": DIALOG},
    ),
    "quadros": (
        "/quadros",
        [("wait", 600)],
        {"abas": "[aria-label=Quadros]", "colunas": "main .board, main .columns >> nth=0"},
    ),
    "propostas": (
        "/propostas",
        [],
        {"lista": "main table, main section.card >> nth=0", "nova": "button:has-text('Nova proposta')",
         "tipo": "main select >> nth=0"},
    ),
    "proposta": (
        "/propostas",
        [("click", "main tbody tr >> nth=0 >> a, main tbody tr >> nth=0"), ("wait", 900)],
        {
            "cliente": "section[aria-labelledby=h-client]",
            "itens": "section[aria-labelledby=h-items]",
            "tipo": "[aria-label='Tipo da proposta']",
            "resumo": "section[aria-labelledby=h-summary]",
            "pdf": "button:has-text('Baixar PDF')",
            "duplicar": "button:has-text('Duplicar')",
        },
    ),
    "proposta_baixo": (
        "/propostas",
        [("click", "main tbody tr >> nth=0 >> a, main tbody tr >> nth=0"), ("wait", 900),
         ("scroll", "section[aria-labelledby=h-terms]")],
        {"condicoes": "section[aria-labelledby=h-terms]",
         "assinatura": "section[aria-labelledby=h-signer]"},
    ),
    # ---------- Fornecedores e produtos
    "produtos": (
        "/fornecedores-produtos",
        [],
        {"abas": "main .tabs", "tabela": "main table", "novo": "button:has-text('Novo produto')",
         "preco": "main table th:has-text('Menor preço')", "antiga": "text=cotação antiga >> nth=0",
         "nicho": "main select >> nth=0"},
    ),
    "produto": (
        "/fornecedores-produtos",
        [("click", "main tbody tr:has-text('Papel A4') >> a, main tbody tr:has-text('Papel A4')"), ("wait", 900)],
        {"dados": "main section.card >> nth=0", "precos": "main section.card >> nth=1"},
    ),
    "fornecedores": (
        "/fornecedores-produtos?aba=fornecedores",
        [("click", "main .tabs >> text=Fornecedores"), ("wait", 600)],
        {"tabela": "main table", "novo": "button:has-text('Novo fornecedor')"},
    ),
    "nichos": (
        "/fornecedores-produtos?aba=nichos",
        [("click", "main .tabs >> text=Nichos"), ("wait", 600)],
        {"lista": "main section.card >> nth=0, main table", "novo": "button:has-text('Novo nicho')"},
    ),
    # ---------- Tarefas e alertas
    "tarefas": (
        "/tarefas",
        [],
        {"abas": "main .tabs", "tabela": "main table", "nova": "button:has-text('Nova tarefa')",
         "minhas": "button:has-text('Minhas tarefas')", "atrasada": "main table .badge >> nth=0",
         "check": "main thead input[type=checkbox]"},
    ),
    "nova_tarefa": (
        "/tarefas",
        [("click", "button:has-text('Nova tarefa')"), ("wait", 600)],
        {"formulario": DIALOG},
    ),
    "tarefa_rascunho": (
        "/tarefas?q=Sem%20pedido",
        [("wait", 600), ("click", "main table tbody tr >> nth=0 >> button >> nth=0, main table tbody tr >> nth=0 >> a >> nth=0"), ("wait", 700)],
        {"rascunho": "[role=dialog] .card:has-text('Rascunho de e-mail ao órgão') || [role=dialog] section:has-text('Rascunho de e-mail ao órgão') || [role=dialog] div:has(> * :text('Rascunho de e-mail ao órgão'))",
         "ia": "[role=dialog] div:has(> * :text('Escrever com IA')) || [role=dialog] :text('Escrever com IA')",
         "formulario": DIALOG},
    ),
    "alertas": (
        "/alertas",
        [("wait", 600)],
        {"regras": "[aria-label='Regras dos alertas']", "lista": "main section.card >> nth=-1"},
    ),
    # ---------- Relatórios
    "relatorios": (
        "/relatorios",
        [("hover", "h1")],
        {"abas": "main .tabs", "filtros": "main select >> nth=0", "resumo": "[aria-label='Resumo do ano']",
         "grafico": "main section.card >> nth=0", "pdf": "button:has-text('Baixar PDF')"},
    ),
    "relatorios_baixo": (
        "/relatorios",
        [("scrollby", 1250)],
        {"orgaos": ".card:has(h2:has-text('Órgãos que mais compraram'))",
         "municipios": ".card:has(h2:text-is('Municípios'))"},
    ),
    # ---------- Usuários
    "usuarios": (
        "/usuarios",
        [],
        {"tabela": "main table", "novo": "button:has-text('Novo usuário')",
         "perfil": "main table td .badge >> nth=1", "senha": "main button:has-text('Definir senha') >> nth=1"},
    ),
    "novo_usuario": (
        "/usuarios",
        [("click", "button:has-text('Novo usuário')"), ("wait", 600)],
        {"formulario": DIALOG, "perfil": f"{DIALOG} >> select, {DIALOG} >> fieldset"},
    ),
    "minha_senha": (
        "/painel",
        [("click", "button[aria-label='Alterar minha senha']"), ("wait", 600)],
        {"formulario": DIALOG, "botao": "button[aria-label='Alterar minha senha']"},
    ),
    # ---------- IA
    "perguntar": (
        "/painel",
        [("click", "button.ask-btn"), ("wait", 700)],
        {"painel": DIALOG, "campo": f"{DIALOG} >> textarea, {DIALOG} >> input"},
    ),
    "follow_up": (
        SEFAZ,
        [("click", "[role=tab]:has-text('Itens e pedidos')"), ("wait", 800),
         ("click", "section.contract button:has-text('Follow-up') >> nth=0"), ("wait", 700)],
        {"formulario": DIALOG},
    ),
}


def box(page: Page, selector: str) -> list[int] | None:
    loc = page.locator(selector).first
    try:
        if loc.count() == 0 or not loc.is_visible():
            return None
        b = loc.bounding_box()
    except Exception:  # noqa: BLE001 - seletor alternativo inválido: segue
        return None
    if b is None:
        return None
    x1, y1 = max(b["x"], 0), max(b["y"], 0)
    x2, y2 = min(b["x"] + b["width"], 1600), min(b["y"] + b["height"], 900)
    if x2 <= x1 or y2 <= y1:
        return None
    return [round(v * SCALE) for v in (x1, y1, x2, y2)]


def run_step(page: Page, step: tuple) -> None:
    kind = step[0]
    if kind == "wait":
        page.wait_for_timeout(step[1])
        return
    if kind == "scrollby":
        page.mouse.move(800, 500)
        page.mouse.wheel(0, step[1])
        page.wait_for_timeout(600)
        return
    loc = None
    for option in step[1].split(", "):
        candidate = page.locator(option).first
        try:
            if candidate.count():
                loc = candidate
                break
        except Exception:  # noqa: BLE001
            continue
    if loc is None:
        print(f"  aviso: passo {step} sem alvo")
        return
    if kind == "click":
        loc.click()
    elif kind == "fill":
        loc.fill(step[2])
    elif kind == "hover":
        loc.hover()
    elif kind == "scroll":
        loc.evaluate("el => el.scrollIntoView({block: 'start'})")
        page.evaluate("() => { const m = document.querySelector('main'); if (m) m.scrollBy(0, -80); window.scrollBy(0, -80); }")
        page.wait_for_timeout(400)


def main() -> None:
    only = set(sys.argv[1:])
    boxes_path = OUT / "boxes.json"
    boxes = json.loads(boxes_path.read_text(encoding="utf-8")) if boxes_path.exists() else {}
    with sync_playwright() as p:
        browser = p.chromium.launch(
            args=[f"--host-resolver-rules=MAP localhost {HOST_IP}", "--lang=pt-BR"],
            env={"LANG": "pt_BR.UTF-8", "LANGUAGE": "pt_BR"},
        )
        options = {"viewport": {"width": 1600, "height": 900}, "device_scale_factor": SCALE,
                   "timezone_id": "America/Sao_Paulo", "locale": "pt-BR",
                   "reduced_motion": "reduce"}
        page = browser.new_page(**options)
        page.goto(BASE + "/login")
        page.get_by_label("E-mail").fill(EMAIL)
        page.get_by_label("Senha").fill(PASSWORD)
        page.get_by_role("button", name="Entrar").click()
        page.wait_for_url("**/painel")
        for name, (path, steps, targets) in SHOTS.items():
            if only and name not in only:
                continue
            if name == "login":
                current = browser.new_page(**options)
                current.goto(BASE + path)
                current.wait_for_load_state("networkidle")
                current.fill("input[type=email]", "carla.mendes@shema.local")
                current.wait_for_timeout(500)
            else:
                current = page
                page.goto(BASE + path)
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(900)
                for step in steps:
                    run_step(page, step)
                page.wait_for_load_state("networkidle")
                page.mouse.move(1599, 899) if not any(s[0] == "hover" for s in steps) else None
                page.wait_for_timeout(500)
            current.screenshot(path=str(OUT / f"{name}.png"))
            boxes[name] = {}
            for target, selector in targets.items():
                for option in selector.split(" || ") if " || " in selector else selector.split(", "):
                    found = box(current, option)
                    if found:
                        boxes[name][target] = found
                        break
                else:
                    print(f"  aviso: {name}.{target} não encontrado")
            print("ok", name, list(boxes[name]))
            if current is not page:
                current.close()
            else:
                page.keyboard.press("Escape")
        browser.close()
    boxes_path.write_text(json.dumps(boxes, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
