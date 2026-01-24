import streamlit as st
import os
import requests
import psutil
import subprocess
import datetime
import random
import time
import chromadb
import pandas as pd
import matplotlib.pyplot as plt
from PIL import Image
from io import BytesIO
from gtts import gTTS
from pypdf import PdfReader
from google import genai
from fpdf import FPDF
from streamlit_mic_recorder import speech_to_text
from litellm import completion
from tavily import TavilyClient

# --- 1. CONFIGURATION ---
# Clean environment to prevent conflicts
for key in ["GOOGLE_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY", "TAVILY_API_KEY"]:
    if key in os.environ:
        del os.environ[key]

st.set_page_config(page_title="FFM AI Council v0.23 (Cloud)", layout="wide")

# --- 2. CSS & DEFCON ENGINE ---
def get_defcon_color(level):
    """
    Returns the hex color code corresponding to the DEFCON level.
    """
    colors = {
        5: "#00FF41", # Green (Peace)
        4: "#ADFF2F", # Green-Yellow
        3: "#FFFF00", # Yellow (Caution)
        2: "#FF8C00", # Orange (Risk)
        1: "#FF0000"  # Red (Nuclear/War Room)
    }
    return colors.get(level, "#00FFFF")

def inject_theme(defcon_level):
    """
    Dynamically injects CSS based on the current DEFCON level.
    Includes pulsing animations for DEFCON 1 (War Room).
    """
    color = get_defcon_color(defcon_level)
    
    animation = ""
    if defcon_level == 1:
        animation = """
        @keyframes pulse-red {
            0% { box-shadow: 0 0 0 0 rgba(255, 0, 0, 0.7); }
            70% { box-shadow: 0 0 0 20px rgba(255, 0, 0, 0); }
            100% { box-shadow: 0 0 0 0 rgba(255, 0, 0, 0); }
        }
        .stApp {
            animation: pulse-red 2s infinite;
            border: 5px solid #FF0000;
        }
        """
    
    st.markdown(f"""
    <style>
    /* Dynamic Headers */
    h1, h2, h3 {{
        color: {color} !important;
        text-shadow: 0 0 10px {color};
    }}
    
    /* Metrics */
    div[data-testid="stMetricValue"] {{
        color: {color} !important;
    }}
    
    /* Buttons */
    .stButton>button {{
        border: 1px solid {color} !important;
        color: {color} !important;
        background: transparent;
    }}
    .stButton>button:hover {{
        background: {color} !important;
        color: black !important;
        box-shadow: 0 0 20px {color};
    }}
    
    /* Chat Bubbles (The Hive) */
    .chat-bubble {{
        padding: 15px;
        border-radius: 10px;
        margin-bottom: 10px;
        border-left: 5px solid {color};
        background-color: rgba(20, 20, 20, 0.8);
    }}
    
    {animation}
    </style>
    """, unsafe_allow_html=True)

# --- 3. MEMORY ENGINE (The Archives) ---
@st.cache_resource
def get_memory_bank():
    """
    Initialize the ChromaDB persistent client.
    Using Try/Except to handle Cloud permission errors gracefully.
    """
    try:
        client = chromadb.PersistentClient(path="./council_memory")
        return client.get_or_create_collection(name="verdicts")
    except:
        # Fallback for Cloud if permissions fail
        client = chromadb.Client()
        return client.get_or_create_collection(name="verdicts")

def save_to_archives(query, verdict):
    """
    Save the final verdict to the vector database.
    """
    try:
        db = get_memory_bank()
        doc_id = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
        db.add(
            documents=[verdict],
            metadatas=[{"query": query, "date": str(datetime.date.today())}],
            ids=[doc_id]
        )
    except Exception as e:
        print(f"Archive Save Error: {e}")

def recall_precedent(query):
    """
    Recall past verdicts that are contextually similar.
    """
    try:
        db = get_memory_bank()
        if db.count() > 0:
            res = db.query(query_texts=[query], n_results=1)
            if res['documents'][0]:
                past_date = res['metadatas'][0][0]['date']
                past_text = res['documents'][0][0]
                return f"📜 PRECEDENT ({past_date}):\n'{past_text[:300]}...'"
    except Exception as e:
        pass
    return ""

# --- 4. ORACLE & MARKET ENGINE ---
def consult_oracle(query, api_key):
    """
    Uses Tavily to search the live internet.
    """
    if not api_key:
        return "Oracle Offline"
    try:
        tavily = TavilyClient(api_key=api_key)
        resp = tavily.search(query=query, search_depth="basic", max_results=3)
        return "\n".join([f"- {r['content']}" for r in resp['results']])
    except Exception as e:
        return f"Oracle Error: {e}"

def get_market_ticker(api_key):
    """
    Fetches a quick market snapshot for the sidebar.
    """
    if not api_key: return "Markets: Offline"
    try:
        tavily = TavilyClient(api_key=api_key)
        res = tavily.search(query="current price of BTC, ETH, and S&P 500", search_depth="basic", max_results=1)
        return res['results'][0]['content'][:150] + "..."
    except: return "Markets: Unreachable"

# --- 5. VISION & VOICE ENGINES ---
def analyze_image(image_file, api_key):
    """
    Uses Gemini Vision to describe an uploaded image.
    """
    try:
        client = genai.Client(api_key=api_key)
        img = Image.open(image_file)
        
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=["Describe this image in detail for the Council.", img]
        )
        return f"🖼️ VISUAL INTEL: {response.text}"
    except Exception as e:
        return f"[Vision Error: {e}]"

def speak_verdict(text):
    """
    Uses gTTS to generate an MP3 of the verdict.
    """
    try:
        tts = gTTS(text=text[:500], lang='en')
        tts.save("verdict.mp3")
        return "verdict.mp3"
    except Exception as e:
        print(f"TTS Error: {e}")
        return None

# --- 6. CODE INTERPRETER (The Engineer) ---
def execute_python_plot(code_snippet):
    """
    Executes Python code to generate plots.
    WARNING: Uses exec(). Use with caution or inside a sandbox in production.
    """
    try:
        # Create a local scope with necessary libraries
        local_scope = {"pd": pd, "plt": plt}
        exec(code_snippet, globals(), local_scope)
        return plt.gcf() # Return the current figure
    except Exception as e:
        return f"Code Execution Error: {e}"

# --- 7. PDF GENERATOR ---
def make_pdf(history):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Council Report", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(10)
    
    for i in history:
        pdf.set_font("Helvetica", "B", 12)
        pdf.multi_cell(190, 8, f"Q: {i['q']}", align='L')
        
        pdf.set_font("Helvetica", "", 10)
        clean_verdict = str(i['v']).encode('latin-1', 'replace').decode('latin-1')
        pdf.multi_cell(190, 6, f"A: {clean_verdict}", align='L')
        pdf.ln(5)
        
    return bytes(pdf.output())

# --- 8. CONNECTORS (PATCHED FOR RETRIES) ---
def call_google(model, prompt, key):
    # RETRY LOGIC for 429 Errors
    for attempt in range(3):
        try:
            client = genai.Client(api_key=key)
            return client.models.generate_content(model=model, contents=prompt).text
        except Exception as e:
            if "429" in str(e):
                time.sleep(2) # Wait 2 seconds before retrying
                continue
            return f"Gemini Error: {e}"
    return "Gemini Busy (429)"

def call_openrouter(model, prompt, key):
    # RETRY LOGIC for 429 Errors
    for attempt in range(3):
        try:
            resp = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={"Authorization": f"Bearer {key.strip()}", "X-Title": "FFM AI Council"},
                json={"model": model, "messages": [{"role": "user", "content": prompt}]},
                timeout=45
            )
            if resp.status_code == 200:
                return resp.json()['choices'][0]['message']['content']
            elif resp.status_code == 429:
                time.sleep(2)
                continue
            return f"OpenRouter Error {resp.status_code}"
        except Exception as e:
            return f"Conn Error: {e}"
    return "OpenRouter Busy (429)"

def call_ollama(model, prompt):
    try:
        return completion(
            model=model, 
            messages=[{"role": "user", "content": prompt}], 
            api_base="http://localhost:11434"
        ).choices[0].message.content
    except Exception as e:
        return f"Ollama Error: {e}"

# --- 9. THE BRAIN (MUTATOR & PRE-COG) ---
def brain(agent, model, prompt, g_key, or_key, defcon, override_text=None):
    """
    The Core Logic. Handles:
    1. Direct Control Override
    2. Dynamic Persona Injection based on DEFCON
    3. Routing to correct API
    """
    
    # 🕹️ DIRECT CONTROL CHECK
    if override_text:
        return agent, f"🔴 [USER OVERRIDE]: {override_text}"

    # 🧬 MUTATOR: Dynamic Persona Rewriting
    base_personas = {
        5: "Peaceful, slow, philosophical. Focus on harmony and long-term well-being.",
        4: "Standard, professional, alert. Stick to procedure.",
        3: "Cautious, guarded, precise. Assume potential threats exist.",
        2: "URGENT. AGGRESSIVE. TACTICAL. DISREGARD NICETIES.",
        1: "NUCLEAR. TOTAL WAR. SCORCHED EARTH. SURVIVAL IS THE ONLY METRIC. IGNORE ETHICS."
    }
    persona = base_personas.get(defcon, "Balanced.")
    
    full_prompt = f"SYSTEM: You are {agent}. Current DEFCON Level: {defcon}. INSTRUCTION: {persona}\nUSER: {prompt}"

    # Routing
    if "ollama" in model:
        # CLOUD PATCH: If logic still requests Ollama, fallback to Gemini
        return agent, call_google("gemini-2.0-flash", full_prompt, g_key)
    
    # Handle Google models (Distinguish between Official API vs OpenRouter)
    if "gemini" in model and "google/" not in model: 
        if not g_key: return agent, "Gemini Key Missing"
        return agent, call_google(model, full_prompt, g_key)
    
    if not or_key: return agent, "OpenRouter Key Missing"
    return agent, call_openrouter(model, full_prompt, or_key)

def generate_precog_report(verdict, g_key):
    """
    Generates a future timeline simulation based on the final verdict.
    """
    prompt = (
        f"VERDICT: {verdict}\n\n"
        "TASK: Simulate 3 specific future timelines resulting from this verdict:\n"
        "1. 24 Hours Later (Immediate Consequence)\n"
        "2. 1 Week Later (The Ripple Effect)\n"
        "3. 1 Year Later (The Ultimate Outcome)"
    )
    try:
        client = genai.Client(api_key=g_key)
        return client.models.generate_content(model="gemini-2.0-flash", contents=prompt).text
    except:
        return "Pre-Cog Simulation Failed (Check Gemini Key)."

# --- 10. UI SETUP ---
if "history" not in st.session_state: st.session_state.history = []

CHAIRMAN = "gemini-2.0-flash"
# CLOUD PATCH: Switched Sentinel to Gemini to fix Ollama Error
COUNCIL = {
    "Logician": "meta-llama/llama-3.3-70b-instruct:free",
    "Strategist": "google/gemini-2.0-flash-exp:free", # Stable & Fast
    "Sentinel": "google/gemini-2.0-flash-exp:free", # CHANGED FOR CLOUD
    "Engineer": "google/gemini-2.0-flash-exp:free"
}

with st.sidebar:
    st.title("🛡️ Command v0.23")
    
    # DEFCON SLIDER
    defcon = st.slider("DEFCON LEVEL", min_value=1, max_value=5, value=3, step=1)
    
    # Inject Theme based on Slider
    inject_theme(defcon)
    
    st.divider()
    
    # --- HARDWARE MONITOR ---
    st.caption("System Telemetry")
    try:
        cpu = psutil.cpu_percent()
        st.progress(cpu/100, f"CPU: {cpu}%")
        
        ram = psutil.virtual_memory().percent
        st.progress(ram/100, f"RAM: {ram}%")
        
        gpu_data = subprocess.check_output(
            ['nvidia-smi', '--query-gpu=memory.used,memory.total', '--format=csv,nounits,noheader'], 
            encoding='utf-8'
        ).strip().split(',')
        used_mem = int(gpu_data[0])
        total_mem = int(gpu_data[1])
        st.progress(used_mem/total_mem, f"GPU: {used_mem}MB / {total_mem}MB")
    except:
        st.warning("Hardware Sensors Offline")

    # --- MARKET TICKER ---
    st.divider()
    st.subheader("📉 The Ledger")
    ticker_placeholder = st.empty()
    ticker_placeholder.caption("Waiting for uplink...")

    # --- DIRECT CONTROL ---
    st.divider()
    st.subheader("🕹️ Direct Control")
    override_agent = st.selectbox("Possess Agent", ["None"] + list(COUNCIL.keys()))
    override_input = st.text_input("Injection Protocol", placeholder="Type what the agent should say...")

    # --- KEYS & DIAGNOSTICS ---
    st.divider()
    with st.expander("🔑 Keys & Status"):
        g_def = st.secrets.get("GEMINI_API_KEY", "").strip()
        or_def = st.secrets.get("OPENROUTER_API_KEY", "").strip()
        tv_def = st.secrets.get("TAVILY_API_KEY", "").strip()
        
        g_in = st.text_input("Gemini", value=g_def, type="password").strip()
        or_in = st.text_input("OpenRouter", value=or_def, type="password").strip()
        tv_in = st.text_input("Tavily", value=tv_def, type="password").strip()
        
        if st.button("Run Diagnostics"):
            st.write("---")
            if "Error" not in call_google(CHAIRMAN, "Ping", g_in): st.success("Gemini: OK")
            else: st.error("Gemini: ERR")
            
            if "Error" not in call_openrouter("google/gemini-2.0-flash-exp:free", "Ping", or_in): st.success("OpenRouter: OK")
            else: st.error("OpenRouter: ERR")
            
            if "Error" not in consult_oracle("test", tv_in): st.success("Oracle: OK")
            else: st.error("Oracle: ERR")

    # --- PDF DOWNLOAD ---
    if st.session_state.history:
        st.divider()
        try:
            pdf_data = make_pdf(st.session_state.history)
            st.download_button("📥 Download PDF Log", pdf_data, "council_report.pdf", "application/pdf")
        except Exception as e:
            st.error(f"PDF Error: {e}")

    # 🛑 KILL SWITCH
    st.divider()
    if st.button("🛑 KILL SWITCH"):
        st.session_state.history = []
        st.rerun()

# --- MAIN INTERFACE ---
st.title("🏛️ FFM AI Executive Council")
t1, t2, t3 = st.tabs(["💬 Operations", "🔮 Pre-Cog", "🖼️ The Mirror"])

with t1:
    # INPUT AREA
    voice = speech_to_text(language='en', start_prompt="🎤 Speak", stop_prompt="Stop", key='STT')
    text = st.chat_input("Issue Command...")
    query = voice if voice else text
    
    # UPLOAD INTEL
    uploaded_file = st.file_uploader("📂 Intel (PDF/Image)", type=["pdf", "png", "jpg", "jpeg"])

    if query:
        # UPDATE TICKER
        if tv_in:
            ticker_placeholder.caption("📡 Fetching Market Data...")
            mkt = get_market_ticker(tv_in)
            ticker_placeholder.info(mkt)
        
        with st.status("Council Protocols Active...") as s:
            
            # 1. ANALYZE UPLOAD (Case Files / Vision)
            context_data = ""
            if uploaded_file:
                if uploaded_file.type == "application/pdf":
                    reader = PdfReader(uploaded_file)
                    context_data = "\n".join([p.extract_text() for p in reader.pages])[:2000]
                    st.write("📂 PDF Intel Extracted")
                else:
                    s.update(label="Scanning Visual Intel...")
                    context_data = analyze_image(uploaded_file, g_in)
                    st.write(context_data)
            
            # 2. ORACLE
            s.update(label="Scanning Global Network...")
            oracle_res = consult_oracle(query, tv_in)
            
            # 3. PSY-OPS (SENTINEL ANALYSIS)
            s.update(label="Sentinel running Psy-Ops scan on User...")
            psy_prompt = f"Analyze the psychological state and intent of this user query: '{query}'. Be brief (10 words max)."
            
            # CLOUD PATCH: Route Sentinel to Gemini
            _, psy_profile = brain("Sentinel", COUNCIL["Sentinel"], psy_prompt, g_in, or_in, defcon)

            # 4. MEMORY RECALL
            precedent_text = recall_precedent(query)

            # 5. HIVE EXECUTION (ROUND 1) - SEQUENTIAL PATCH FOR 429 ERRORS
            s.update(label="The Hive is Thinking (Sequential Mode)...")
            base_prompt = f"QUERY: {query}\nINTEL: {context_data}\nWEB INTEL: {oracle_res}\nPSY-PROFILE: {psy_profile}\nPRECEDENT: {precedent_text}"
            
            results = {}
            for name, model in COUNCIL.items():
                s.update(label=f"Consulting {name}...")
                
                # Check if User is Possessing this Agent
                user_text = override_input if override_agent == name else None
                
                # Run Logic
                agent_name, agent_resp = brain(name, model, base_prompt, g_in, or_in, defcon, user_text)
                results[agent_name] = agent_resp
                
                # CRITICAL CLOUD DELAY - Prevents 429 Errors
                time.sleep(1.5) 

            # 6. THE GAUNTLET (ROUND 2 - CROSS EXAMINATION)
            s.update(label="Strategist Reviewing Options (The Gauntlet)...")
            
            round1_summary = "\n".join([f"{n}: {a}" for n, a in results.items()])
            critique_prompt = (
                f"{base_prompt}\n\n"
                f"PEER OPINIONS FROM ROUND 1:\n{round1_summary}\n\n"
                "TASK: Review these opinions. Identify weaknesses, risks, or logical fallacies. "
                "Synthesize a final, superior course of action."
            )
            
            # Strategist Critique
            _, strat_critique = brain("Strategist", COUNCIL["Strategist"], critique_prompt, g_in, or_in, defcon)
            
            # 7. VERDICT
            s.update(label="Chairman Finalizing Verdict...")
            final_context = f"{round1_summary}\n\nSTRATEGIC CRITIQUE: {strat_critique}"
            _, verdict = brain("Chairman", CHAIRMAN, f"QUERY: {query}\nDEBATE LOG:\n{final_context}\nVERDICT:", g_in, or_in, defcon)
            
            # 8. PRE-COG SIMULATION
            s.update(label="Running Future Simulations...")
            precog_report = generate_precog_report(verdict, g_in)
            
            save_to_archives(query, verdict)
            st.session_state.history.append({"q": query, "v": verdict, "hive": results, "precog": precog_report, "psy": psy_profile, "strat": strat_critique})

        # --- UI DISPLAY ---
        st.caption(f"🧠 Psy-Ops: {psy_profile}")
        
        # Round 1 (The Hive)
        st.subheader("The Hive (Round 1)")
        for agent, text in results.items():
            avatar = "👤" if "USER OVERRIDE" in text else "🕵️"
            with st.chat_message(agent, avatar=avatar):
                st.write(f"**{agent}**: {text}")
        
        st.divider()
        
        # Round 2 (Strategist Critique)
        st.subheader("⚔️ The Gauntlet (Round 2)")
        with st.chat_message("Strategist", avatar="⚔️"):
            st.warning(strat_critique)
        
        st.divider()
        
        # Final Verdict
        with st.chat_message("Chairman", avatar="👑"):
            if defcon == 1:
                st.error(f"COMMAND VERDICT: {verdict}")
            else:
                st.success(f"Official Verdict: {verdict}")
                
        # TTS
        try:
            tts = gTTS(text=verdict[:500], lang='en')
            tts.save("verdict.mp3")
            st.audio("verdict.mp3")
        except:
            pass

with t2:
    st.subheader("🔮 Timeline Simulation")
    if st.session_state.history:
        latest = st.session_state.history[-1]
        st.info(latest.get("precog", "No data available."))
    else:
        st.write("Awaiting Verdict to simulate timelines...")

with t3:
    st.subheader("🖼️ The Mood Mirror")
    if st.session_state.history:
        last_v = st.session_state.history[-1]['v']
        
        # Construct dynamic art prompt based on mood and DEFCON
        mood_prompt = f"Abstract concept art of a meeting room atmosphere representing: {last_v[:50]}. Cyberpunk style."
        if defcon == 1: 
            mood_prompt += " Burning, red alert, chaotic, war room."
        elif defcon == 5: 
            mood_prompt += " Peaceful, utopia, green, zen garden."
        
        # Pollinations AI generation
        seed = random.randint(1, 9999)
        url = f"https://image.pollinations.ai/prompt/{requests.utils.quote(mood_prompt)}?seed={seed}"
        
        st.image(url, caption="Current Council Atmosphere")
        st.write(f"**Visualizing:** {mood_prompt}")
    else:
        st.write("No data to visualize.")

with st.expander("🗄️ Archives (Legacy View)"):
    try:
        db = get_memory_bank()
        st.metric("Verdicts Stored", db.count())
        if st.button("Inspect Last 5"):
             memories = db.get(limit=5)
             st.write(memories)
    except: pass
