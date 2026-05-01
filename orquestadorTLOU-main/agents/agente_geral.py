"""
Agente especialista em informações gerais sobre The Last of Us.
Cobre: jogos lançados, empresa, plataformas, datas, curiosidades.
"""

from agno.agent import Agent
from agno.models.google import Gemini

_agent: Agent | None = None


def _get_agent() -> Agent:
    global _agent
    if _agent is None:
        _agent = Agent(
            name="Agente Geral TLOU",
            model=Gemini(id="gemini-2.5-flash"),
            instructions=[
                "Você é um especialista em informações gerais sobre The Last of Us.",
                "Responda sobre: jogos lançados, Naughty Dog, plataformas, datas de lançamento,",
                "  DLCs, série da HBO, vendas, prêmios e curiosidades sobre a franquia.",
                "Seja informativo e direto.",
                "Responda sempre em português.",
                "Se houver histórico de conversa, use-o para manter a coerência.",
            ],
            markdown=False,
        )
    return _agent


def responder(pergunta: str, contexto: str = "") -> str:
    try:
        agent = _get_agent()
        mensagem = f"{contexto}\n\nPergunta: {pergunta}" if contexto else pergunta
        response = agent.run(mensagem, stream=False)
        content = response.content or ""
        if content.strip().startswith("{"):
            return "⚠️ Serviço temporariamente indisponível (quota ou erro de API). Tente novamente em instantes."
        return content
    except Exception as e:
        return f"⚠️ Erro ao consultar o agente: {e}"
