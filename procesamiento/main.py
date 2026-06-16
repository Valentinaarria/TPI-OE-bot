# main.py
import logging
import os
import telebot
from telebot.types import Message
from typing import Dict, Callable, Any
import datos.database as db
import procesamiento.estados as est
import  procesamiento.flujo as flujo
import utils.mensajes as msg


MAPA_ESTADOS: Dict[str, Callable[[telebot.TeleBot, Message, Dict[str, Any], str], None]] = {
    est.IDENTIFICACION_CLIENTE: flujo.procesar_identificacion,
    est.REGISTRO_CONTACTO_DEUDA: flujo.procesar_contacto_deuda,
    est.EVALUACION_RETENCION: flujo.procesar_evaluacion_retencion,
    est.SELECCION_LOGISTICA: flujo.procesar_seleccion_logistica,
    est.COORDINACION_DOMICILIO: flujo.procesar_coordinacion_domicilio,
    est.CONFIRMACION_SUCURSAL: flujo.procesar_confirmacion_sucursal,
}




logging.basicConfig(level=logging.INFO, format='%(asctime)s - [%(levelname)s] - %(message)s')

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("Falta la variable de entorno TELEGRAM_BOT_TOKEN")

bot = telebot.TeleBot(TOKEN)

# =====================================================================
# 🗺️ MAPEO DE LA MÁQUINA DE ESTADOS (El Diccionario de Ruteo)
# =====================================================================
# Asociamos cada estado directamente con la función que debe ejecutarlo.
# main.py - Fragmento del Diccionario de Ruteo



@bot.message_handler(commands=['start', 'baja'])
def inicio(message: Message) -> None:
    """
    Manejador para los comandos /start y /baja. Inicia el flujo de conversación
    limpiando cualquier sesión previa y estableciendo el estado inicial.
    """
    chat_id = message.chat.id
    db.eliminar_sesion(chat_id)

    db.cambiar_estado_usuario(chat_id, nuevo_estado=est.IDENTIFICACION_CLIENTE)

    bot.send_message(chat_id, msg.PROCESOS['BIENVENIDA'])


@bot.message_handler(func=lambda message: True)
def manejador_central_estados(message: Message) -> None:
    """
    Manejador central que recibe todos los mensajes de texto.
    Obtiene el estado actual del usuario y delega el procesamiento a la
    función correspondiente según el `MAPA_ESTADOS`.
    """
    chat_id = message.chat.id
    texto = message.text.strip()

    sesion = db.obtener_sesion(chat_id)
    if not sesion:
        bot.send_message(chat_id, msg.ERRORES['COMANDO_DESCONOCIDO'])
        return

    estado_actual = sesion['estado']
    funcion_a_ejecutar = MAPA_ESTADOS.get(estado_actual)

    if funcion_a_ejecutar:
        funcion_a_ejecutar(bot, message, sesion, texto)
    else:
        bot.send_message(chat_id, msg.ERRORES['SESION_INVALIDA'])
        db.eliminar_sesion(chat_id)


if __name__ == '__main__':
    db.iniciar_base_datos()
    print("Bot con Despacho por Diccionario iniciado...")
    bot.infinity_polling()