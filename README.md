# 🏛️ FFM AI Executive Council (Cloud Edition)

> **v0.23 Omnibus** | *The "God Mode" Decision Engine*

The **FFM AI Executive Council** is an advanced multi-agent deliberation system designed to simulate a high-stakes corporate war room. It forces four distinct AI personalities to debate, critique, and vote on your queries in real-time.

**Status:** 🟢 Cloud-Native (Deployable to Streamlit Community Cloud)

---

## ⚡ Key Features

* **🛡️ The War Room (DEFCON System):** A dynamic 5-level alert system. Dragging the slider to **DEFCON 1** triggers "Nuclear" protocols, injecting aggressive, survivalist personas into the agents and pulsing the UI red.
* **🐝 The Hive (Sequential Processing):** Four specialized agents debate your query:
    * **🕵️ The Sentinel (Gemini Flash):** Psy-ops, safety, and risk profiling.
    * **📐 The Logician (Llama 3.3 70B):** Pure logic and cold reasoning.
    * **⚔️ The Strategist (Gemini Flash):** Machiavellian tactics and long-term planning.
    * **🛠️ The Engineer (Gemini Flash):** Technical feasibility and code generation.
* **🔮 The Pre-Cog Engine:** Post-verdict simulation that predicts timelines **24 Hours**, **1 Week**, and **1 Year** into the future based on the Council's decision.
* **🖼️ The Mood Mirror:** Generates abstract cyberpunk art (via Pollinations.ai) visualizing the "vibe" of the boardroom.
* **🕹️ Direct Control:** Allows the user to "possess" any agent and force them to speak specific text during the debate.
* **🌐 The Oracle:** Integrated **Tavily Search** for real-time stock prices, news, and fact-checking.

---

## 🛠️ Tech Stack

* **Frontend:** Streamlit
* **AI Brains:** Google Gemini 2.0 Flash, Meta Llama 3.3 (via OpenRouter)
* **Memory:** ChromaDB (Ephemeral for Cloud)
* **Search:** Tavily API
* **Voice/Vision:** Google Gemini Vision, gTTS (Google Text-to-Speech)

---

## 🚀 Deployment Guide (Streamlit Cloud)

This system is optimized for **Streamlit Community Cloud** (Free Tier).

### 1. Prerequisites
You need API Keys for:
* **Google Gemini:** [Get Key](https://aistudio.google.com/app/apikey)
* **OpenRouter:** [Get Key](https://openrouter.ai/)
* **Tavily Search:** [Get Key](https://tavily.com/)

### 2. Installation
1.  Fork this repository.
2.  Go to **[share.streamlit.io](https://share.streamlit.io/)** and deploy the app.
3.  In the "Advanced Settings" -> "Secrets" menu, paste your keys:
    ```toml
    GEMINI_API_KEY = "your_key"
    OPENROUTER_API_KEY = "your_key"
    TAVILY_API_KEY = "your_key"
    ```

### 3. Usage Protocols
* **Standard Ops:** Set DEFCON to 3. Ask a question.
* **Crisis Ops:** Set DEFCON to 1. The agents will prioritize survival over ethics.
* **Override:** Use the "Direct Control" sidebar to inject commands if an agent hesitates.

---

*Built for the FFM Command.*
