import google.generativeai as genai
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
import os
import json

from excel_manager import (
    guardar_reserva_wifi,
    guardar_reserva_camaras,
    guardar_reserva_multimedia,
    guardar_pago,
)

genai.configure(api_key=" ")
model = genai.GenerativeModel('gemini-1.5-flash')

app = Flask(__name__)

# ============================================================
# MEMORIA EN RAM (reemplazada por JSON en el siguiente paso)
# Estructura por número:
# {
#   "historial": [...],
#   "estado": "idle" | "wifi" | "camaras" | "multimedia" | "pagos",
#   "datos": { campos recolectados hasta ahora },
#   "esperando": campo actual a completar | None
# }
# ============================================================
sesiones = {}
MAX_TURNOS = 20


CONTEXTO_EMPRESA = """
Eres Vicky, asistente virtual de 'Multinetpython -u bot_twilio.py' en Argentina.
Respondé siempre en español informal (tuteo), amable y conciso.

=== SERVICIOS ===
1. Instalación de WiFi — planes: 50Mb $10.000 / 100Mb $15.000 / 300Mb $20.000
2. Instalación de cámaras de seguridad
3. Plataforma de contenido multimedia (TV, películas, series)
4. Pago de cuota mensual

=== SOPORTE TÉCNICO ===
Sin internet: pedile que reinicie el router (desenchufar 30 seg).
Si no se soluciona: decile que un técnico lo llama en menos de 24 hs.

=== HORARIOS ===
Atención humana: lunes a sábado de 8 a 20 hs.

=== FORMAS DE PAGO ===
Efectivo (al momento de la instalación) o transferencia bancaria.

=== REGLAS ===
- No inventes precios ni servicios fuera de este prompt.
- Si no sabés algo, derivá a un agente humano.
- Nunca digas que sos una IA. Sos Vicky de Internet VIP.
- Cuando el cliente quiera contratar o pagar, respondé ÚNICAMENTE con:
  ACCION: wifi | camaras | multimedia | pago
- Para soporte o consultas generales, respondé normalmente sin usar ACCION.
"""

PROMPTS = {
    "nombre":           "¿Me decís tu nombre completo?",
    "telefono":         "¿Y tu número de teléfono de contacto?",
    "direccion":        "¿Me podés dar tu dirección? Podés escribirla o compartir tu ubicación por WhatsApp (📎 → Ubicación). Si no podés, decime en qué barrio o zona vivís.",
    "plan_wifi":        "¿Qué plan te interesa?\n• 50 Mb — $10.000/mes\n• 100 Mb — $15.000/mes\n• 300 Mb — $20.000/mes",
    "cantidad_camaras": "¿Cuántas cámaras necesitarías instalar?",
    "forma_pago":       "¿Cómo preferís abonar?\n• Efectivo (al momento de la instalación)\n• Transferencia bancaria",
    "comprobante":      "¡Genial! Para confirmar tu reserva envianos el comprobante de transferencia como imagen por acá.",
    "ok_efectivo":      "¡Listo! Tu reserva quedó registrada. Un agente te va a contactar pronto para coordinar la instalación. ¡Gracias!",
    "ok_comprobante":   "¡Recibimos tu comprobante! Un agente lo va a verificar y te confirmamos a la brevedad. ¡Gracias!",
}

SECUENCIA = {
    "wifi":       ["nombre", "telefono", "direccion", "plan_wifi",   "forma_pago"],
    "camaras":    ["nombre", "telefono", "direccion", "cantidad_camaras", "forma_pago"],
    "multimedia": ["nombre", "telefono", "direccion", "forma_pago"],
    "pagos":      ["nombre", "telefono", "forma_pago"],
}


# ============================================================
# HELPERS
# ============================================================
def get_sesion(numero):
    if numero not in sesiones:
        sesiones[numero] = {"historial": [], "estado": "idle", "datos": {}, "esperando": None}
    return sesiones[numero]

def guardar_turno(sesion, rol, texto):
    sesion["historial"].append({"role": rol, "parts": [texto]})
    if len(sesion["historial"]) > MAX_TURNOS:
        sesion["historial"] = sesion["historial"][-MAX_TURNOS:]

def maps_url(lat, lon):
    return f"https://www.google.com/maps?q={lat},{lon}"

def siguiente_campo(servicio, datos):
    for campo in SECUENCIA[servicio]:
        if not datos.get(campo):
            return campo
    return None

def guardar_en_excel(servicio, datos, numero):
    datos.setdefault("telefono", numero)
    if servicio == "wifi":
        guardar_reserva_wifi(datos)
    elif servicio == "camaras":
        guardar_reserva_camaras(datos)
    elif servicio == "multimedia":
        guardar_reserva_multimedia(datos)
    elif servicio == "pagos":
        guardar_pago(datos)

def reset_sesion(sesion):
    sesion["estado"]    = "idle"
    sesion["datos"]     = {}
    sesion["esperando"] = None


# ============================================================
# DETECCIÓN DE INTENCIÓN CON GEMINI (solo en modo idle)
# ============================================================
def consultar_gemini(sesion, mensaje):
    base = [
        {"role": "user",  "parts": [CONTEXTO_EMPRESA]},
        {"role": "model", "parts": ["Entendido, soy Vicky de Internet VIP."]},
    ]
    try:
        chat = model.start_chat(history=base + sesion["historial"])
        resp = chat.send_message(mensaje)
        texto = resp.text.strip()
        guardar_turno(sesion, "user", mensaje)
        guardar_turno(sesion, "model", texto)
        return texto
    except Exception as e:
        print(f"[ERROR Gemini] {e}")
        return "Disculpame, tuvimos un problemita. ¿Me repetís?"


# ============================================================
# MÁQUINA DE ESTADOS
# ============================================================
def manejar_recoleccion(numero, mensaje, lat=None, lon=None, media_url=None):
    sesion    = get_sesion(numero)
    servicio  = sesion["estado"]
    datos     = sesion["datos"]
    esperando = sesion["esperando"]

    # Guardar el dato recibido según el campo esperado
    if esperando == "nombre":
        datos["nombre"] = mensaje

    elif esperando == "telefono":
        datos["telefono"] = mensaje

    elif esperando == "direccion":
        if lat and lon:
            datos["direccion_texto"] = f"Lat: {lat}, Lon: {lon}"
            datos["maps_url"]        = maps_url(lat, lon)
        else:
            datos["direccion_texto"] = mensaje
            datos["maps_url"]        = ""

    elif esperando == "plan_wifi":
        datos["plan"] = mensaje

    elif esperando == "cantidad_camaras":
        datos["cantidad_camaras"] = mensaje

    elif esperando == "forma_pago":
        if "transf" in mensaje.lower():
            datos["forma_pago"] = "Transferencia"
        else:
            datos["forma_pago"] = "Efectivo"

    elif esperando == "comprobante":
        url = media_url or mensaje
        datos["comprobante_url"] = url
        guardar_en_excel(servicio, datos, numero)
        reset_sesion(sesion)
        return PROMPTS["ok_comprobante"]

    # Determinar el próximo campo a pedir
    proximo = siguiente_campo(servicio, datos)

    if proximo is None:
        # Todos los campos recolectados
        if datos.get("forma_pago") == "Transferencia":
            sesion["esperando"] = "comprobante"
            return PROMPTS["comprobante"]
        else:
            guardar_en_excel(servicio, datos, numero)
            reset_sesion(sesion)
            return PROMPTS["ok_efectivo"]

    sesion["esperando"] = proximo
    return PROMPTS[proximo]


# ============================================================
# RUTA PRINCIPAL
# ============================================================
@app.route('/bot', methods=['POST'])
def bot():
    mensaje   = request.form.get('Body', '').strip()
    numero    = request.form.get('From', 'desconocido').strip()
    lat       = request.form.get('Latitude')
    lon       = request.form.get('Longitude')
    media_url = request.form.get('MediaUrl0', '')

    sesion = get_sesion(numero)

    if sesion["estado"] != "idle":
        # Estamos en medio de un formulario
        if media_url and sesion["esperando"] == "comprobante":
            respuesta = manejar_recoleccion(numero, mensaje, lat, lon, media_url)
        else:
            respuesta = manejar_recoleccion(numero, mensaje, lat, lon)

    else:
        # Modo libre: Gemini decide qué hacer
        respuesta_ia = consultar_gemini(sesion, mensaje)

        if respuesta_ia.upper().startswith("ACCION:"):
            accion = respuesta_ia.split(":", 1)[1].strip().lower()

            if accion in SECUENCIA:
                sesion["estado"]    = accion
                sesion["datos"]     = {}
                primer_campo        = SECUENCIA[accion][0]
                sesion["esperando"] = primer_campo

                nombres = {
                    "wifi":       "instalación de WiFi",
                    "camaras":    "instalación de cámaras",
                    "multimedia": "la plataforma multimedia",
                    "pagos":      "el pago de tu cuota",
                }
                respuesta = f"¡Perfecto! Te ayudo con {nombres[accion]}. Necesito unos datos.\n\n{PROMPTS[primer_campo]}"
            else:
                respuesta = "¿En qué te puedo ayudar?"
        else:
            respuesta = respuesta_ia

    twilio_resp = MessagingResponse()
    twilio_resp.message(respuesta)
    return str(twilio_resp)


@app.route('/health', methods=['GET'])
def health():
    from flask import jsonify
    return jsonify({"status": "ok", "sesiones_activas": len(sesiones)})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)