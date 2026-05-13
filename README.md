# Sistema Multi-Agente — The Last of Us

Chatbot especializado em The Last of Us com roteamento automático para agentes especialistas, construído com **zero custo de tokens** para orquestração.

---

## Índice

1. [Visão Geral](#visão-geral)
2. [Arquitetura](#arquitetura)
3. [Estrutura de Arquivos](#estrutura-de-arquivos)
4. [Fluxo de Funcionamento](#fluxo-de-funcionamento)
5. [Componentes](#componentes)
   - [Orquestrador (router.py)](#orquestrador-routerpy)
   - [Memória (memory.py)](#memória-memorypy)
   - [Agente História](#agente-história)
   - [Agente Gameplay](#agente-gameplay)
   - [Agente Geral](#agente-geral)
   - [Fallback (fallback.json)](#fallback-fallbackjson)
6. [Interfaces](#interfaces)
   - [CLI (main.py)](#cli-mainpy)
   - [Web — Streamlit (app.py)](#web--streamlit-apppy)
7. [Palavras-chave](#palavras-chave)
8. [Tecnologias](#tecnologias)
9. [Configuração e Instalação](#configuração-e-instalação)
10. [Executando o Projeto](#executando-o-projeto)
11. [Decisões de Design](#decisões-de-design)

---

## Visão Geral

O Orquestrador é um sistema multi-agente que responde perguntas exclusivamente sobre a franquia **The Last of Us**. O diferencial principal é que **a camada de roteamento não consome tokens de IA**: detecção de tema, classificação de categoria e respostas fora do assunto são feitas inteiramente com regras baseadas em palavras-chave e arquivos locais.

Tokens só são consumidos quando um agente especialista é chamado para gerar uma resposta real.

---

## Arquitetura

```
┌─────────────────────────────────────────────────────────────┐
│                      Interface do Usuário                    │
│              CLI (main.py)  │  Web (app.py / Streamlit)     │
└─────────────────────────┬───────────────────────────────────┘
                          │ pergunta + memória
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    Orquestrador (router.py)                  │
│                                                             │
│  1. É follow-up? ──► sim ──► reutiliza última categoria     │
│        │ não                                                 │
│        ▼                                                     │
│  2. Contém keywords TLOU? ──► não ──► fallback.json         │
│        │ sim                                                 │
│        ▼                                                     │
│  3. Score história vs gameplay ──► categoria vencedora      │
│        │                                                     │
│        ▼                                                     │
│  4. Chama agente especialista                               │
└────────┬────────────────────────────────────────────────────┘
         │
         ├──► Agente História  (agno + Gemini 2.5 Flash)
         ├──► Agente Gameplay  (agno + Gemini 2.5 Flash)
         └──► Agente Geral     (agno + Gemini 2.5 Flash)
```

---

## Estrutura de Arquivos

```
orquestrador/
├── main.py              # Interface CLI
├── app.py               # Interface web (Streamlit)
├── router.py            # Orquestrador central — roteamento sem IA
├── memory.py            # Contexto de conversa (últimos N turnos)
├── fallback.json        # Respostas para perguntas fora do tema
├── requirements.txt     # Dependências Python
├── .env                 # Variáveis de ambiente (não versionar)
├── .env.example         # Modelo de configuração
└── agents/
    ├── __init__.py
    ├── agente_historia.py   # Especialista em narrativa e lore
    ├── agente_gameplay.py   # Especialista em mecânicas e dicas
    └── agente_geral.py      # Especialista em informações da franquia
```

---

## Fluxo de Funcionamento

```
Usuário → pergunta
    │
    ▼
[1] É follow-up curto? (≤ 5 palavras + histórico existente)
    │ sim → reutiliza última categoria (sem reclassificar)
    │ não ↓
    ▼
[2] Contém palavras-chave TLOU?
    │ não → escolhe frase aleatória do fallback.json → exibe
    │ sim ↓
    ▼
[3] Classificar categoria por pontuação de palavras-chave
    │   score_historia > score_gameplay → "historia"
    │   score_gameplay > score_historia → "gameplay"
    │   empate ou nenhum              → "geral"
    ↓
[4] Montar prompt: contexto da memória + pergunta
    │
    ▼
[5] Agente especialista (Gemini 2.5 Flash via agno)
    │
    ▼
[6] Retorna (resposta, categoria) → interface exibe
    │
    ▼
[7] Salva na memória (apenas respostas reais, não fallback)
```

---

## Componentes

### Orquestrador (`router.py`)

Ponto central de decisão do sistema. Não consome tokens — toda lógica é baseada em strings.

**Função pública:**

```python
def rotear(pergunta: str, memoria: ContextMemory) -> tuple[str, str | None]
```

Retorna `(resposta, categoria)`. Categoria é `None` quando cai no fallback.

**Lógica interna:**

| Passo | Função | Custo |
|-------|--------|-------|
| Detectar follow-up | `memoria.eh_followup()` | 0 tokens |
| Detectar tema TLOU | `_detectar_tlou()` — keywords | 0 tokens |
| Classificar categoria | `_classificar_categoria()` — score | 0 tokens |
| Fallback | `_carregar_fallback()` — JSON local | 0 tokens |
| Resposta real | agente especialista | tokens aqui |

---

### Memória (`memory.py`)

Armazena os últimos N turnos da conversa para manter coerência em perguntas de follow-up.

**Classe:** `ContextMemory(max_turns=3)`

| Método | Descrição |
|--------|-----------|
| `adicionar(pergunta, resposta, categoria)` | Salva o turno; descarta os mais antigos se exceder `max_turns` |
| `tem_contexto()` | Retorna `True` se houver histórico |
| `eh_followup(pergunta)` | `True` se ≤ 5 palavras e há histórico |
| `formatar_contexto()` | Retorna histórico como string para o prompt |

**Atributo especial:** `ultima_categoria` — lembrado entre turnos para reutilização em follow-ups sem recusto de classificação.

**Exemplo de contexto formatado:**
```
Histórico da conversa:
Usuário: Quem é Joel?
Assistente: Joel Miller é um sobrevivente endurecido...
Usuário: E a Ellie?
Assistente: Ellie Williams é uma adolescente imune...
```

---

### Agente História

**Arquivo:** `agents/agente_historia.py`
**Modelo:** `gemini-2.5-flash`
**Instância:** singleton (criado na primeira chamada, reutilizado nas demais)

**Especialidade:**
- Personagens (Joel, Ellie, Abby, Tess, Tommy, Riley, Dina...)
- Eventos da trama e cronologia
- Lore e backstory
- Finais e conclusões
- Relações entre personagens

**Prompt do sistema:**
> Você é um especialista na história e narrativa de The Last of Us (Part I e Part II). Responda sobre: personagens, lore, cronologia, eventos da trama e finais. Seja preciso, direto e evite spoilers desnecessários sem aviso. Responda sempre em português.

---

### Agente Gameplay

**Arquivo:** `agents/agente_gameplay.py`
**Modelo:** `gemini-2.5-flash`
**Instância:** singleton

**Especialidade:**
- Armas e equipamentos
- Crafting e recursos
- Stealth e combate
- Upgrades e builds
- Dificuldades e modos de jogo
- Coletáveis e troféus
- Dicas e estratégias

**Prompt do sistema:**
> Você é um especialista em gameplay de The Last of Us (Part I e Part II). Responda sobre: armas, stealth, crafting, builds, combate, dificuldades e dicas. Dê respostas práticas e objetivas — foco em ajudar o jogador. Responda sempre em português.

---

### Agente Geral

**Arquivo:** `agents/agente_geral.py`
**Modelo:** `gemini-2.5-flash`
**Instância:** singleton

**Especialidade:**
- Jogos lançados e suas versões
- Naughty Dog (estúdio desenvolvedor)
- Plataformas (PS3, PS4, PS5, PC)
- Datas de lançamento e DLCs
- Série da HBO
- Vendas e prêmios
- Curiosidades sobre a franquia

**Prompt do sistema:**
> Você é um especialista em informações gerais sobre The Last of Us. Responda sobre: jogos lançados, Naughty Dog, plataformas, datas de lançamento, DLCs, série da HBO, vendas, prêmios e curiosidades sobre a franquia.

---

### Fallback (`fallback.json`)

20 frases temáticas exibidas aleatoriamente quando a pergunta não é sobre The Last of Us. Nenhum token consumido.

**Exemplos:**
- `"Hoje só falamos de The Last of Us."`
- `"Esse assunto não sobreviveu ao apocalipse."`
- `"Pergunta fora da zona de quarentena."`
- `"Os vagalumes pedem perguntas sobre The Last of Us."`
- `"Sobreviva fazendo uma pergunta sobre The Last of Us."`

---

## Interfaces

### CLI (`main.py`)

Interface de linha de comando. Loop simples com `input()`.

**Execução:** `python main.py`

**Comportamento:**
- Exibe banner de boas-vindas
- Loop infinito até `sair` / `exit` / `quit` / `Ctrl+C`
- Prefixos de categoria na resposta: `[História]`, `[Gameplay]`, `[Geral]`, `[Fallback]`

**Exemplo de sessão:**
```
=======================================================
  Sistema Multi-Agente — The Last of Us
  Digite 'sair' para encerrar.
=======================================================

Você: Quem é Joel?

[História] Joel Miller é um sobrevivente endurecido que perdeu sua filha...

Você: E a Ellie?

[História] Ellie Williams é uma adolescente imune ao fungo Cordyceps...

Você: Como funciona o crafting?

[Gameplay] No crafting de TLOU você combina materiais coletados...
```

---

### Web — Streamlit (`app.py`)

Interface visual com histórico de chat, sidebar informativa e botão de limpeza.

**Execução:** `streamlit run app.py`

**Funcionalidades:**
- Chat com histórico persistente na sessão
- Ícone e label por categoria (`📖 Agente História`, `🎮 Agente Gameplay`, `🌍 Agente Geral`, `🚫 Fora do tema`)
- Sidebar com explicação do sistema
- Botão "Limpar conversa" que reseta histórico e memória
- Spinner durante consulta ao agente

**Ícones por categoria:**

| Categoria | Ícone | Label |
|-----------|-------|-------|
| história | 📖 | Agente História |
| gameplay | 🎮 | Agente Gameplay |
| geral | 🌍 | Agente Geral |
| fallback | 🚫 | Fora do tema |

---

## Palavras-chave

### Detecção TLOU (49 entradas)

Determina se a pergunta é sobre o universo do jogo. Basta uma correspondência.

| Grupo | Exemplos |
|-------|---------|
| Títulos | `the last of us`, `tlou`, `part i`, `part ii`, `part 1`, `part 2`, `left behind` |
| Personagens | `joel`, `ellie`, `abby`, `tess`, `tommy`, `riley`, `dina`, `jesse`, `henry`, `sam`, `bill`, `sarah` |
| Nomes completos | `joel miller`, `ellie williams`, `abby anderson` |
| Inimigos/Fungos | `cordyceps`, `clicker`, `bloater`, `runner`, `stalker`, `infectado(s)`, `infected` |
| Fungos | `fungo(s)`, `esporo(s)` |
| Fações | `vagalume(s)`, `firefly`, `fireflies`, `wlf`, `rattler` |
| Locações | `jackson`, `seattle`, `boston`, `pittsburgh` |
| Criadores | `naughty dog`, `neil druckmann` |

### Classificação História (≈60 entradas)

Score por correspondência. Palavras agrupadas por tema:

- **Narrativa:** `história`, `lore`, `enredo`, `cronologia`, `timeline`, `final`, `evento`, `cena`, `cutscene`, `flashback`
- **Relações:** `filha`, `filho`, `pai`, `mãe`, `irmão`, `amigo`, `parceiro`, `amor`, `família`
- **Ações narrativas:** `morreu`, `morte`, `matou`, `sobreviveu`, `traiu`, `mentiu`
- **Contexto:** `passado`, `origem`, `backstory`, `segredo`, `pandemia`, `apocalipse`, `infecção`
- **Interrogativas:** `por que`, `porque`, `o que aconteceu`, `motivação`, `razão`

### Classificação Gameplay (≈103 entradas)

Score por correspondência. Maior conjunto de palavras-chave.

- **Armas:** `arma`, `pistola`, `revólver`, `rifle`, `espingarda`, `arco`, `flecha`, `faca`, `molotov`, `explosivo`
- **Crafting:** `craft`, `crafting`, `álcool`, `pano`, `tesoura`, `fita`, `lâmina`, `sucata`, `suprimentos`
- **Inventário:** `inventário`, `bolsa`, `espaço no inventário`, `loot`
- **Upgrades:** `upgrade`, `habilidade`, `skill`, `perk`, `build`, `banco de trabalho`, `workbench`
- **Combate:** `combate`, `matar`, `derrotar`, `eliminar`, `enfrentar`, `vencer`, `inimigo`
- **Sobrevivência:** `curar`, `saúde`, `vida`, `hp`, `bandagem`, `kit médico`, `sobreviver`
- **Stealth:** `furtivo`, `stealth`, `esconder`, `agachar`, `silencioso`, `detectado`, `distração`
- **Dificuldade:** `dificuldade`, `modo`, `grounded`, `survivor`, `fácil`, `normal`
- **Coletáveis:** `colecionável`, `troféu`, `conquista`, `achievement`, `artefato`, `diário`
- **Dicas:** `dica`, `tutorial`, `guia`, `walkthrough`, `estratégia`, `mecânica`

### Regra de Desempate

```
score_historia > score_gameplay  →  "historia"
score_gameplay > score_historia  →  "gameplay"
ambos == 0  ou  empate           →  "geral"
```

---

## Tecnologias

| Tecnologia | Versão | Papel |
|-----------|--------|-------|
| Python | 3.11+ | Linguagem principal |
| [agno](https://github.com/agno-agi/agno) | latest | Framework de agentes IA |
| Google Gemini | 2.5 Flash | Modelo de linguagem dos agentes |
| Streamlit | latest | Interface web |
| python-dotenv | latest | Gerenciamento de variáveis de ambiente |

**Modelo escolhido — Gemini 2.5 Flash:**
- Alta velocidade de resposta
- Boa relação custo/qualidade
- Suporte nativo a contexto extenso
- Respostas em português de qualidade

---

## Configuração e Instalação

### 1. Pré-requisitos

- Python 3.11 ou superior
- Chave de API do Google (Google AI Studio)

### 2. Clonar e preparar ambiente

```bash
# Criar e ativar ambiente virtual
python -m venv venv
source venv/bin/activate      # Linux/Mac
# venv\Scripts\activate       # Windows

# Instalar dependências
pip install -r requirements.txt
```

### 3. Configurar variável de ambiente

```bash
cp .env.example .env
```

Edite o `.env` e adicione sua chave:

```env
GOOGLE_API_KEY=AIza...sua_chave_aqui...
```

> A chave pode ser obtida gratuitamente em [aistudio.google.com](https://aistudio.google.com).

### 4. `requirements.txt`

```
agno
google-genai
python-dotenv
streamlit
```

---

## Executando o Projeto

### Interface CLI (terminal)

```bash
python main.py
```

### Interface Web (Streamlit)

```bash
streamlit run app.py
```

A interface web abre automaticamente em `http://localhost:8501`.

---

## Decisões de Design

### Por que roteamento sem IA?

Usar um modelo de linguagem para detectar se uma pergunta é sobre TLOU e para classificar a categoria seria mais flexível, mas consumiria tokens em **100% das perguntas** — incluindo as descartadas pelo fallback. Com keywords:

- Detecção e classificação: **0 tokens**
- Fallback: **0 tokens**
- Custo real: **apenas nas respostas dos agentes**

### Por que singletons nos agentes?

Cada agente (`agente_historia.py`, etc.) usa o padrão singleton: a instância `Agent` é criada uma vez e reutilizada em todas as chamadas. Isso evita overhead de instanciação repetida e mantém a configuração (model, instructions) consistente.

### Por que `max_turns=3` na memória?

Três turnos é suficiente para manter coerência em conversas normais (follow-ups encadeados) sem inflar desnecessariamente o tamanho do prompt enviado ao Gemini.

### Por que o agente Geral como desempate?

Perguntas ambíguas (sem keywords claras de história ou gameplay) vão para o Agente Geral, que tem o escopo mais amplo da franquia. Ele consegue lidar tanto com curiosidades técnicas quanto com perguntas mal formuladas, servindo como "coringa" inteligente.

### Por que Streamlit?

Prototipagem rápida de UI de chat em Python puro, sem necessidade de backend separado ou JavaScript. A sessão do Streamlit (`st.session_state`) gerencia tanto o histórico visual quanto a instância da memória de forma natural.
#   A g e n t e T L O U  
 