"""
Orquestrador central do sistema.

Fluxo:
  1. Verifica se é follow-up → reusa última categoria (zero tokens extras)
  2. Detecta The Last of Us por palavras-chave (zero tokens)
  3. Não é TLOU → retorna frase do fallback.json (zero tokens)
  4. É TLOU → classifica categoria por palavras-chave (zero tokens)
  5. Chama o agente especialista correto (tokens usados aqui)
"""

import json
import random
from pathlib import Path

from memory import ContextMemory
from agents.agente_historia import responder as historia
from agents.agente_gameplay import responder as gameplay
from agents.agente_geral import responder as geral


# ---------------------------------------------------------------------------
# Palavras-chave de detecção — sem IA, sem custo de tokens
# ---------------------------------------------------------------------------

_TLOU_KEYWORDS = {
    "the last of us", "tlou", "joel", "ellie", "abby", "tess", "tommy",
    "riley", "dina", "jesse", "henry", "sam", "bill", "sarah",
    "cordyceps", "clicker", "bloater", "runner", "stalker",
    "infectado", "infectados", "infected",
    "fungo", "fungos", "esporo", "esporos",
    "vagalume", "vagalumes", "firefly", "fireflies",
    "jackson", "seattle", "boston", "pittsburgh",
    "naughty dog", "neil druckmann",
    "part i", "part ii", "part 1", "part 2",
    "left behind", "wlf", "rattler",
    "joel miller", "ellie williams", "abby anderson",
}

_HISTORIA_KEYWORDS = {
    # Narrativa
    "história", "historia", "lore", "enredo", "narrativa", "trama", "plot",
    "cronologia", "linha do tempo", "timeline",
    "final", "endings", "ending", "conclusão", "conclusao",
    "evento", "acontecimento", "cena", "cutscene", "flashback",
    # Personagens e relações
    "personagem", "protagonista", "antagonista",
    "filha", "filho", "pai", "mãe", "mae", "irmão", "irmao",
    "amigo", "amiga", "parceiro", "parceira", "amor", "relacionamento",
    "relação", "relacao", "família", "familia",
    # Ações narrativas
    "morreu", "morte", "matou", "quem matou", "assassinou",
    "sobreviveu", "traiu", "traição", "traicao", "mentiu",
    "aconteceu", "o que aconteceu", "por que", "porque",
    "motivação", "motivacao", "razão", "razao",
    # Contexto de lore
    "passado", "origem", "backstory", "segredo", "verdade",
    "infecção", "infeccao", "pandemia", "apocalipse",
}

_GAMEPLAY_KEYWORDS = {
    # Palavra-chave principal
    "gameplay", "jogar", "jogar o jogo", "como jogar",
    # Armas e equipamentos
    "arma", "armas", "weapon", "weapons",
    "pistola", "revólver", "revolver", "rifle", "espingarda", "shotgun",
    "arco", "flecha", "arrow", "faca", "lança-chamas",
    "bomba", "molotov", "coquetel molotov", "explosivo",
    "silenciador", "mira", "pontaria",
    # Crafting e itens
    "craft", "crafting", "craftar", "fabricar", "criar item",
    "alcool", "álcool", "pano", "tesoura", "fita", "lâmina", "lamina",
    "ferramenta", "sucata", "suprimento", "suprimentos", "loot",
    "inventário", "inventario", "bolsa", "espaço no inventário",
    # Progressão e upgrades
    "upgrade", "upgrades", "melhorar", "aprimorar", "atualizar",
    "habilidade", "habilidades", "skill", "skills", "perk",
    "build", "árvore de habilidades", "arvore de habilidades",
    "banco de trabalho", "workbench",
    # Combate e sobrevivência
    "combate", "combat", "batalha", "luta",
    "matar", "derrotar", "eliminar", "enfrentar", "vencer",
    "como matar", "como derrotar", "como passar", "como vencer", "como enfrentar",
    "inimigo", "inimigos", "enemy", "enemies",
    "curar", "cura", "saúde", "saude", "vida", "hp",
    "bandagem", "kit médico", "kit medico", "primeiros socorros",
    "sobreviver", "sobrevivência", "sobrevivencia",
    # Furtividade
    "furtivo", "stealth", "stealth kill", "matar furtivamente",
    "esconder", "se esconder", "agachar", "silencioso",
    "detectado", "alerta", "distração", "distrair",
    "ouvir", "audição", "modo ouça",
    # Dificuldade e modos
    "dificuldade", "difficulty", "modo", "dificil", "difícil",
    "fácil", "facil", "normal", "grounded", "survivor",
    # Coletáveis e troféus
    "colecionável", "colecionavel", "troféu", "trofeu",
    "conquista", "achievement", "artefato", "diário", "diario", "nota",
    # Guias e dicas
    "dica", "dicas", "tip", "tips", "tutorial", "guia", "walkthrough",
    "estratégia", "estrategia", "tática", "tatica", "passo a passo",
    "mecânica", "mecanica",
    # Recursos
    "munição", "municao", "recurso", "recursos",
    "ataque", "defesa", "esquivar", "esquiva",
}

# Mapeamento categoria → função do agente
_AGENTES = {
    "historia": historia,
    "gameplay": gameplay,
    "geral": geral,
}


# ---------------------------------------------------------------------------
# Funções internas
# ---------------------------------------------------------------------------

def _normalizar(texto: str) -> str:
    return texto.lower().strip()


def _detectar_tlou(pergunta: str) -> bool:
    texto = _normalizar(pergunta)
    return any(kw in texto for kw in _TLOU_KEYWORDS)


def _classificar_categoria(pergunta: str) -> str:
    texto = _normalizar(pergunta)
    score_historia = sum(1 for kw in _HISTORIA_KEYWORDS if kw in texto)
    score_gameplay = sum(1 for kw in _GAMEPLAY_KEYWORDS if kw in texto)

    if score_historia == 0 and score_gameplay == 0:
        return "geral"
    if score_historia == score_gameplay:
        return "geral"  # empate real → agente geral decide
    return "historia" if score_historia > score_gameplay else "gameplay"


def _carregar_fallback() -> str:
    caminho = Path(__file__).parent / "fallback.json"
    with open(caminho, encoding="utf-8") as f:
        frases = json.load(f)
    return random.choice(frases)


# ---------------------------------------------------------------------------
# Ponto de entrada público
# ---------------------------------------------------------------------------

def rotear(pergunta: str, memoria: ContextMemory) -> tuple[str, str | None]:
    """
    Roteia a pergunta para o agente correto.

    Retorna (resposta, categoria_usada).
    categoria_usada é None quando cai no fallback.
    """

    # 1. Follow-up curto → aproveita última categoria (sem reclassificar)
    if memoria.eh_followup(pergunta) and memoria.ultima_categoria:
        categoria = memoria.ultima_categoria
        contexto = memoria.formatar_contexto()
        resposta = _AGENTES[categoria](pergunta, contexto)
        return resposta, categoria

    # 2. Não é sobre TLOU → fallback sem IA
    if not _detectar_tlou(pergunta):
        return _carregar_fallback(), None

    # 3. É TLOU → classificar categoria (palavras-chave, sem IA)
    categoria = _classificar_categoria(pergunta)

    # 4. Montar contexto e chamar agente especialista
    contexto = memoria.formatar_contexto()
    resposta = _AGENTES[categoria](pergunta, contexto)
    return resposta, categoria
