"""
Memória de contexto simples.
Armazena os últimos N turnos para que perguntas de follow-up
(ex.: "E por quê?") mantenham coerência com a conversa anterior.
"""


class ContextMemory:
    def __init__(self, max_turns: int = 3):
        self._history: list[dict] = []
        self.max_turns = max_turns
        # Última categoria usada — permite reutilizar sem reclassificar
        self.ultima_categoria: str | None = None

    def adicionar(self, pergunta: str, resposta: str, categoria: str | None = None) -> None:
        self._history.append({"usuario": pergunta, "assistente": resposta})
        if len(self._history) > self.max_turns:
            self._history.pop(0)
        if categoria:
            self.ultima_categoria = categoria

    def tem_contexto(self) -> bool:
        return len(self._history) > 0

    def eh_followup(self, pergunta: str) -> bool:
        """Detecta perguntas curtas que provavelmente são continuações."""
        palavras = pergunta.strip().split()
        return self.tem_contexto() and len(palavras) <= 5

    def formatar_contexto(self) -> str:
        """Retorna o histórico formatado para inclusão no prompt."""
        if not self._history:
            return ""
        linhas = ["Histórico da conversa:"]
        for turno in self._history:
            linhas.append(f"Usuário: {turno['usuario']}")
            linhas.append(f"Assistente: {turno['assistente']}")
        return "\n".join(linhas)
