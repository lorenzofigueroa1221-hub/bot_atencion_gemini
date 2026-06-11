from flask import Flask, request, jsonify
import google.generativeai as genai

genai.configure(api_key="AIzaSyAFrnZ8GAk9KTnWI9ud8EqNsyKF7woFDN0")
model = genai.GenerativeModel('gemini-1.5-flash')

app = Flask(__name__)

# Diccionario para gestionar el estado de cada cliente (Barbería, iPhone, Soporte, etc.)
user_states = {}

@app.route('/bot', methods=['POST'])
def bot():
    data = request.json
    print(f"Datos recibidos del celular: {data}")
    
    # Extraemos datos según lo que vimos en tu consola de Python
    user_phone = data.get('sender') 
    raw_message = data.get('message', '')
    user_message = raw_message.strip().lower()
    
    if not user_phone:
        return jsonify({"replies": []})

    # Recuperamos en qué parte del árbol está el usuario
    state = user_states.get(user_phone, 'INICIO')

    # --- LÓGICA DEL ÁRBOL DE DECISIÓN ---
    if state == 'INICIO':
        if "menu" in user_message or "hola" in user_message:
            reply = (
                "*Bienvenido al Sistema de Atención Automática* 🌐\n\n"
                "Seleccioná una opción para ayudarte:\n"
                "1. 📶 Soporte Técnico Internet\n"
                "2. 📱 Ventas iPhone / Ganadería\n"
                "3. 💈 Turnos Barbería\n"
                "4. 🛠️ Mecánica de Motos\n"
                "5. 🤖 Consultar a la IA (Gemini)\n"
                "6. 👤 Hablar con un representante"
            )
            user_states[user_phone] = 'MENU_PRINCIPAL'
        else:
            reply = "Por favor, escribe *Menu* para comenzar."

    elif state == 'MENU_PRINCIPAL':
        if user_message == '1':
            reply = "Has seleccionado *Soporte Técnico*. ¿Tu problema es con la conexión wifi o con el equipo físico?"
            user_states[user_phone] = 'INICIO' # Aquí puedes profundizar más el árbol
        elif user_message == '2':
            reply = "En *Ventas* tenemos iPhone 13/14 y ganado Brangus disponible. ¿Qué buscas hoy?"
            user_states[user_phone] = 'INICIO'
        elif user_message == '3':
            reply = "¡Genial! Los turnos disponibles en la *Barbería* son por la tarde. ¿Te anoto uno?"
            user_states[user_phone] = 'INICIO'
        elif user_message == '4':
            reply = "Servicio técnico para Corven y Honda Wave. Describe brevemente el problema de tu moto."
            user_states[user_phone] = 'INICIO'
        elif user_message == '5':
            reply = "Conectando con Gemini... (Próximamente esta opción usará tu API Key)."
            user_states[user_phone] = 'INICIO'
        elif user_message == '6':
            reply = "Un representante humano se comunicará contigo a la brevedad. ¡Gracias!"
            user_states[user_phone] = 'INICIO'
        else:
            reply = "Opción no válida. Por favor, elige un número del 1 al 6."

    # --- RETORNO DE LA RESPUESTA ---
    return jsonify({
        "replies": [
            {
                "message": reply # Clave 'message' para que AutoResponder la lea
            }
        ]
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)