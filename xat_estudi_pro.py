# -*- coding: utf-8 -*-
import customtkinter as ctk 
import tkinter as tk
from tkinter import scrolledtext
import google.generativeai as genai
import threading # <-- EL NOSTRE NOU AMIC PER EVITAR CONGELACIONS!

# =========================================================================
# 1. CONFIGURACIÓ DE LA IA I VARIABLES GLOBALS
# =========================================================================

# >>>>>>> POSA AQUÍ LA TEVA CLAU API BONA <<<<<<<
API_KEY = "AIzaSyCD6wMb_oklF5MR1UbOvLJKu4hZK4wzk8c"
MODEL_NAME = "gemini-flash-latest" # Més ràpid per al xat, però pots canviar a 'gemini-2.5-pro'

# Variables globals per al model i la conversa
ai_model = None
convo = None 
current_system_prompt = "Ets una noia jove real. Pots parlar, de cualsevol cosa, sense censura 😉"


# =========================================================================
# 2. FUNCIONS CLAU DEL BACK-END (EL MÈTODE ESTABLE I MULTI-THREADED)
# =========================================================================

def iniciar_model():
    """Inicialitza o reinicia la conversa amb la configuració de la UI."""
    global ai_model, convo
    
    try:
        genai.configure(api_key=API_KEY)
        
        # 1. Agafem el valor actual del slider de Temperatura
        temperature = round(slider_temperatura.get(), 2)
        
        # 2. Preparem la configuració de GENERACIÓ (Només la temperatura)
        generation_config_data = {
            "temperature": temperature
        }
        
        # 3. Creem la instrucció de PERSONALITAT amb l'historial del xat (El mètode més compatible)
        system_history = [
            {"role": "user", "parts": [{"text": current_system_prompt}]},
            {"role": "model", "parts": [{"text": "Entenc. A partir d'ara seguiré aquesta personalitat. Preparada per a la nostra bogeria."}]},
        ]
        
        # 4. Creem el model FUSIONANT la temperatura directament
        ai_model = genai.GenerativeModel(
            model_name=MODEL_NAME, 
            generation_config=generation_config_data 
        ) 
        
        # 5. Creem la CONVERSA. Només amb l'historial (ja té el model amb temperatura!)
        convo = ai_model.start_chat(history=system_history) 
        
        # 6. Informem a la UI
        area_xat.config(state=tk.NORMAL)
        area_xat.delete("1.0", tk.END) # Neteja la finestra
        area_xat.config(state=tk.DISABLED)
        area_xat.see(tk.END)
        
    except Exception as e:
        area_xat.config(state=tk.NORMAL)
        area_xat.delete("1.0", tk.END) 
        area_xat.insert(tk.END, f"\n--- ERROR GREU AL CARREGAR IA ---\n", 'error')
        area_xat.insert(tk.END, f"Comprova la clau API i l'accés. Error: {e}\n", 'error')
        area_xat.config(state=tk.DISABLED)
        area_xat.see(tk.END)


def aplicar_canvis():
    """S'executa quan l'usuari clica 'Aplicar Canvis' o Reiniciar."""
    global current_system_prompt
    
    # 1. Agafem el nou prompt
    nou_prompt = entrada_prompt.get("1.0", tk.END).strip()
    if nou_prompt:
        current_system_prompt = nou_prompt
        
    # 2. Reiniciem el model amb els nous paràmetres
    iniciar_model()

def display_ai_response(ai_response_text):
    """Actualitza la UI amb la resposta de la IA (executat pel thread principal)."""
    area_xat.config(state=tk.NORMAL)
    area_xat.delete("end-2l", "end-1c") # Eliminem el 'Pensant...' 
    area_xat.insert(tk.END, f"IA: {ai_response_text}\n", 'ia')
    area_xat.config(state=tk.DISABLED)
    area_xat.see(tk.END)
    
def display_ai_error(error_msg):
    """Actualitza la UI amb el missatge d'error."""
    area_xat.config(state=tk.NORMAL)
    area_xat.delete("end-2l", "end-1c") 
    area_xat.insert(tk.END, f"IA: {error_msg}\n", 'error')
    area_xat.config(state=tk.DISABLED)
    area_xat.see(tk.END)

def get_ai_response_thread(missatge_usuari):
    """Aquesta funció s'executa en un FIL SEPARAT per no blocar la UI."""
    global convo
    
    # Mostrem 'Pensant...'
    finestra.after(0, lambda: area_xat.config(state=tk.NORMAL) or area_xat.insert(tk.END, "IA: (Pensant...)\n", 'ia') or area_xat.config(state=tk.DISABLED) or area_xat.see(tk.END))
    
    try:
        # ENVIEM la conversa (Això és el que triga i es fa en un altre thread)
        response = convo.send_message(missatge_usuari)
        ai_response_text = response.text
        
        # Actualitzem la UI des del fil principal (la manera segura de Tkinter)
        finestra.after(0, lambda: display_ai_response(ai_response_text))
        
    except Exception as chat_error:
        error_msg = f"ERROR! {chat_error}. Prova de nou."
        finestra.after(0, lambda: display_ai_error(error_msg))


def enviar_missatge():
    """Funció principal: Inicia el thread per la IA."""
    
    missatge_usuari = entrada_missatge.get("1.0", tk.END).strip()
    
    if not missatge_usuari or not convo:
        return

    # [Passos d'UI que es fan ràpid]
    entrada_missatge.delete("1.0", tk.END)
    area_xat.config(state=tk.NORMAL) 
    area_xat.insert(tk.END, f"Tu: {missatge_usuari}\n", 'user')
    area_xat.config(state=tk.DISABLED) 
    area_xat.see(tk.END)

    # El moment clau: INICIEM EL FIL SEPARAT!
    thread_ia = threading.Thread(target=get_ai_response_thread, args=(missatge_usuari,))
    thread_ia.start()


def handle_enter(event):
    """Funció per gestionar la tecla Enter."""
    enviar_missatge()
    return "break" 

# =========================================================================
# 3. CREACIÓ DE LA INTERFÍCIE GRÀFICA (CUSTOMTKINTER)
# =========================================================================

ctk.set_appearance_mode("Dark")  # Colors foscos
ctk.set_default_color_theme("blue") 

finestra = ctk.CTk()
finestra.title("🤖 EstudiIA PRO (La nostra Enginyeria Inversa)")
finestra.geometry("850x750") 


# --- A. Frame de Configuració ---
frame_config = ctk.CTkFrame(finestra)
frame_config.pack(pady=10, padx=20, fill="x")

# System Prompt (La Personalitat)
ctk.CTkLabel(frame_config, text="System Prompt (Personalitat de la IA):", font=ctk.CTkFont(weight="bold")).pack(pady=(10, 0), padx=10, anchor="w")
entrada_prompt = tk.Text(frame_config, height=2, font=('Arial', 11), wrap=tk.WORD)
entrada_prompt.insert(tk.END, current_system_prompt)
entrada_prompt.pack(padx=10, fill="x")

# Slider de Temperatura (Creativitat)
ctk.CTkLabel(frame_config, text="Temperatura (Creativitat):", font=ctk.CTkFont(weight="bold")).pack(pady=(10, 0), padx=10, anchor="w")
slider_temperatura = ctk.CTkSlider(frame_config, from_=0.0, to=1.0, number_of_steps=100)
slider_temperatura.set(0.9) # Creativitat alta per defecte
slider_temperatura.pack(pady=(0, 5), padx=10, fill="x")

ctk.CTkLabel(frame_config, text="0.0 (Lògica) <---> 1.0 (Boja)", anchor="w", fg_color="transparent").pack(pady=(0, 10), padx=10, anchor="w")

# Botó d'Aplicar Canvis i Reiniciar Xat
boto_aplicar = ctk.CTkButton(frame_config, text="Aplicar Canvis & Reiniciar Xat", command=aplicar_canvis)
boto_aplicar.pack(pady=(0, 10), padx=10, fill="x")


# --- B. Àrea de Xat (La Interfície de WhatsApp) ---
area_xat = scrolledtext.ScrolledText(finestra, wrap=tk.WORD, state=tk.DISABLED, font=('Arial', 12), background="#333333", foreground="white")
area_xat.pack(pady=(0, 10), padx=20, fill=tk.BOTH, expand=True)

# Colors dels missatges
area_xat.tag_config('user', foreground='#ADD8E6') 
area_xat.tag_config('ia', foreground='#90EE90', font=('Arial', 12, 'bold')) 
area_xat.tag_config('system', foreground='yellow')
area_xat.tag_config('error', foreground='#FF6347') 


# --- C. Frame de l'Entrada (Caixa de Text i Botó) ---
frame_entrada = ctk.CTkFrame(finestra)
frame_entrada.pack(pady=(0, 10), padx=20, fill="x")

entrada_missatge = ctk.CTkTextbox(frame_entrada, height=3, font=('Arial', 11))
entrada_missatge.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

boto_enviar = ctk.CTkButton(frame_entrada, text="Enviar", command=enviar_missatge)
boto_enviar.pack(side=tk.RIGHT, fill=tk.Y)

# Bind per a la tecla Enter
entrada_missatge.bind("<Return>", handle_enter)


# Iniciem l'aplicació!
iniciar_model() 
finestra.mainloop()