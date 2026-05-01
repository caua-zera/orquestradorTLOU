"""
Agente especialista em história e narrativa de The Last of Us.
Cobre: lore, personagens, cronologia, eventos, finais.
"""

from agno.agent import Agent
from agno.models.google import Gemini

_agent: Agent | None = None


def _get_agent() -> Agent:
    global _agent
    if _agent is None:
        _agent = Agent(
            name="Agente História TLOU",
            model=Gemini(id="gemini-2.5-flash"),
            instructions=[
                "Você é um especialista na história e narrativa de The Last of Us (Part I e Part II).",
                "Responda sobre: personagens, lore, cronologia, eventos da trama e finais.",
                "Seja preciso, direto e evite spoilers desnecessários sem aviso.",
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
