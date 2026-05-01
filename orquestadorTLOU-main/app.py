"""
Frontend Streamlit do sistema multi-agente TLOU.
Roda com: streamlit run app.py
"""

import streamlit as st
from dotenv import load_dotenv

from memory import ContextMemory
from router import rotear

load_dotenv()

st.set_page_config(
    page_title="The Last of Us — Multi-Agente",
    page_icon="🍄",
    layout="centered",
)

st.title("🍄 The Last of Us — Multi-Agente")
st.caption("Pergunte sobre história, gameplay ou curiosidades de TLOU.")

if "memoria" not in st.session_state:
    st.session_state.memoria = ContextMemory(max_turns=3)

if "mensagens" not in st.session_state:
    st.session_state.mensagens = []

with st.sidebar:
    st.header("Como funciona")
    st.markdown(
        """
        **Agentes disponíveis:**
        - 📖 **História** — lore, personagens, cronologia
        - 🎮 **Gameplay** — armas, stealth, dicas, crafting
        - 🌍 **Geral** — empresa, plataformas, datas

        **Sem IA** para:
        - Detectar se é TLOU (keywords)
        - Classificar categoria (keywords)
        - Perguntas fora do tema (JSON local)
        """
    )
    if st.button("🗑️ Limpar conversa"):
        st.session_state.mensagens = []
        st.session_state.memoria = ContextMemory(max_turns=3)
        st.rerun()

_ICONE = {"historia": "📖", "gameplay": "🎮", "geral": "🌍", None: "🚫"}
_LABEL = {
    "historia": "Agente História",
    "gameplay": "Agente Gameplay",
    "geral":    "Agente Geral",
    None:       "Fora do tema",
}

for msg in st.session_state.mensagens:
    with st.chat_message(msg["role"]):
        if msg["role"] == "assistant" and "categoria" in msg:
            cat   = msg["categoria"]
            icone = _ICONE.get(cat, "💬")
            label = _LABEL.get(cat, "")
            st.caption(f"{icone} {label}")
        st.write(msg["content"])

pergunta = st.chat_input("Faça sua pergunta sobre The Last of Us...")

if pergunta:
    st.session_state.mensagens.append({"role": "user", "content": pergunta})
    with st.chat_message("user"):
        st.write(pergunta)

    with st.chat_message("assistant"):
        with st.spinner("Consultando agente..."):
            resposta, categoria = rotear(pergunta, st.session_state.memoria)

        icone = _ICONE.get(categoria, "💬")
        label = _LABEL.get(categoria, "")
        st.caption(f"{icone} {label}")
        st.write(resposta)

    if categoria is not None:
        st.session_state.memoria.adicionar(pergunta, resposta, categoria)

    st.session_state.mensagens.append({
        "role":      "assistant",
        "content":   resposta,
        "categoria": categoria,
    })
