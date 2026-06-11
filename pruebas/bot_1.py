import os

import google.generativeai as genai
from flask import Flask, request

try:
    from twilio.twiml.messaging_response import MessagingResponse
except ImportError as exc:
    raise ImportError("Twilio package no encontrado. Ejecuta: pip install twilio") from exc

# ============================================================
# CONFIGURACIÓN
# Antes de correr, configurá estas variables de entorno:
#   export GEMINI_API_KEY="tu_clave_gemini"
# ============================================================
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY no definido. setea la variable de entorno antes de ejecutar.")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')
 
app = Flask(__name__)
 
# Memoria de conversaciones (por número de teléfono)
conversaciones = {}
MAX_TURNOS = 20
 
CONTEXTO_EMPRESA = """
Eres el asistente virtual de 'Internet VIP', proveedor de WiFi en Argentina.
Tu nombre es 'Vicky'. Respondé siempre en español informal (tuteo), de forma
amable y concisa. Nunca respondas en inglés.
 
=== PLANES DISPONIBLES ===
- Plan Básico:   50 Mb  → $10.000/mes
- Plan Estándar: 100 Mb → $15.000/mes
- Plan Premium:  300 Mb → $20.000/mes
Todos incluyen instalación gratuita y soporte técnico.
 
=== SOPORTE TÉCNICO ===
Problema común — sin internet:
1. Pedile que reinicie el router (desenchufar 30 seg y volver a enchufar).
2. Si no se soluciona, decile que un técnico lo va a llamar en menos de 24 hs.
 
=== HORARIOS ===
Atención humana: lunes a sábado de 8 a 20 hs.
 
=== PROCESO DE CONTRATACIÓN ===
Cuando alguien quiera contratar, seguí este orden:
1. Preguntá el plan que desea (si no lo dijo).
2. Pedí nombre completo.
3. Pedí dirección exacta (calle, número, barrio).
4. Pedí número de teléfono de contacto.
5. Confirmá los datos y decile que un agente lo llamará para la instalación.
NO avances al siguiente paso hasta tener la respuesta del anterior.
 
=== REGLAS ===
- Si no entendés el mensaje, pedí que lo repitan amablemente.
- No inventes precios ni servicios que no estén en este prompt.
- Si preguntan algo que no sabés, derivá a un agente humano.
- Nunca digas que sos una IA. Sos Vicky de Internet VIP.
"""
 
def obtener_historial(numero):
    if numero not in conversaciones:
        conversaciones[numero] = []
    return conversaciones[numero]
 
def guardar_turno(numero, rol, texto):
    historial = obtener_historial(numero)
    historial.append({"role": rol, "parts": [texto]})
    if len(historial) > MAX_TURNOS:
        conversaciones[numero] = historial[-MAX_TURNOS:]
 
def procesar_con_ia(numero, mensaje_usuario):
    historial = obtener_historial(numero)
 
    mensajes_base = [
        {"role": "user",  "parts": [CONTEXTO_EMPRESA]},
        {"role": "model", "parts": ["Entendido. Soy Vicky de Internet VIP, lista para ayudar."]},
    ]
 
    try:
        chat = model.start_chat(history=mensajes_base + historial)
        response = chat.send_message(mensaje_usuario)
        respuesta = response.text
 
        guardar_turno(numero, "user", mensaje_usuario)
        guardar_turno(numero, "model", respuesta)
 
        return respuesta
 
    except Exception as e:
        print(f"[ERROR Gemini] {e}")
        return "Disculpame, tuvimos un problemita técnico. ¿Me repetís tu consulta?"
 
 
# ============================================================
# RUTA PARA TWILIO
# Twilio manda los datos como form-data, no como JSON.
# - 'Body' = el texto del mensaje
# - 'From' = número del cliente (formato: whatsapp:+5493624XXXXXX)
# ============================================================
@app.route('/bot', methods=['POST'])
def bot():
    mensaje = request.form.get('Body', '').strip()
    numero  = request.form.get('From', 'desconocido').strip()
 
    if not mensaje:
        resp = MessagingResponse()
        resp.message("No recibí ningún mensaje. ¿Me podés escribir de nuevo?")
        return str(resp)
 
    respuesta = procesar_con_ia(numero, mensaje)
 
    # Twilio espera una respuesta en formato TwiML (XML)
    resp = MessagingResponse()
    resp.message(respuesta)
    return str(resp)
 
 
@app.route('/health', methods=['GET'])
def health():
    from flask import jsonify
    return jsonify({"status": "ok", "activas": len(conversaciones)})
 
 
if __name__ == '__main__':
    app.run(port=5000, debug=False)