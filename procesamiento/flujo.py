# flujo.py
from telebot import types, TeleBot
from telebot.types import Message
from typing import Dict, Any
import datos.database as db
import estados as est
import utils.mensajes as msg
import utils.helpers as hlp  # Importamos tus nuevas funciones auxiliares


def procesar_identificacion(bot: TeleBot, message: Message, sesion: Dict[str, Any], texto: str) -> None:
    """
    Procesa la fase de identificación del cliente. Verifica el DNI, controla los
    intentos fallidos y, si el cliente es válido, lo deriva al flujo de deuda
    o de retención según corresponda.

    Args:
        bot (TeleBot): Instancia del bot de Telegram.
        message (Message): Objeto del mensaje recibido.
        sesion (Dict[str, Any]): Datos de la sesión actual del usuario.
        texto (str): Texto del mensaje del usuario (DNI).
    """
    chat_id = message.chat.id
    cliente = db.buscar_cliente_en_db(texto)
    intentos = sesion.get('intentos_dni', 0)

    # 1. Validación de existencia y estado activo
    if not cliente or not bool(cliente['activo']):
        intentos += 1
        db.actualizar_intentos_dni(chat_id, intentos)

        if intentos >= 3:
            hlp.derivar_a_humano(bot, chat_id, msg.ERRORES['MAX_INTENTOS_DNI'])
        else:
            bot.send_message(chat_id, msg.PROCESOS['DNI_NO_ENCONTRADO'])
        return

    # Si el cliente es válido, lo asociamos a la sesión y reiniciamos el contador
    db.cambiar_estado_usuario(chat_id, sesion['estado'], dni=cliente['dni'])
    
    # 2. Evaluación Financiera (Decisión de ruteo modularizada)
    deuda = float(cliente['deuda'])
    if deuda > 0:
        hlp.iniciar_flujo_deuda(bot, chat_id, cliente, deuda)
    else:
        hlp.iniciar_flujo_retencion(bot, chat_id, cliente, deuda)


def procesar_contacto_deuda(bot: TeleBot, message: Message, sesion: Dict[str, Any], texto: str) -> None:
    """
    Procesa la fase de registro de contacto para clientes con deuda.
    Registra el teléfono y finaliza el trámite.

    Args:
        bot (TeleBot): Instancia del bot de Telegram.
        message (Message): Objeto del mensaje recibido.
        sesion (Dict[str, Any]): Datos de la sesión actual del usuario.
        texto (str): Texto del mensaje del usuario (teléfono).
    """
    chat_id = message.chat.id

    # Auxiliares para loguear y cerrar el flujo de forma estándar
    hlp.registrar_auditoria("ALERTA COBRANZAS", sesion, detalle=f"Teléfono: {texto}")
    hlp.finalizar_tramite_exitoso(bot, chat_id, msg.FIN_TRAMITE['BAJA_CON_DEUDA'])


def procesar_evaluacion_retencion(bot: TeleBot, message: Message, sesion: Dict[str, Any], texto: str) -> None:
    """
    Procesa la decisión del cliente sobre la oferta de retención.
    Maneja la aceptación, el rechazo o una opción inválida.

    Args:
        bot (TeleBot): Instancia del bot de Telegram.
        message (Message): Objeto del mensaje recibido.
        sesion (Dict[str, Any]): Datos de la sesión actual del usuario.
        texto (str): Texto del mensaje del usuario (decisión).
    """
    chat_id = message.chat.id
    
    if msg.BOTONES['ACEPTAR_OFERTA'] in texto:
        hlp.manejar_retencion_exitosa(bot, chat_id, sesion)
    elif msg.BOTONES['RECHAZAR_OFERTA'] in texto:
        hlp.iniciar_flujo_baja_definitiva(bot, chat_id, sesion)
    else:
        bot.send_message(chat_id, msg.ERRORES['OPCION_INVALIDA'])
        # Opcional: Reenviar el mensaje con los botones para facilitar la interacción
        hlp.iniciar_flujo_retencion(bot, chat_id, sesion, sesion['deuda'])

def procesar_seleccion_logistica(bot: TeleBot, message: Message, sesion: Dict[str, Any], texto: str) -> None:
    """
    Procesa la selección del método de devolución de equipos.

    Args:
        bot (TeleBot): Instancia del bot de Telegram.
        message (Message): Objeto del mensaje recibido.
        sesion (Dict[str, Any]): Datos de la sesión actual del usuario.
        texto (str): Texto del mensaje del usuario (método de logística).
    """
    chat_id = message.chat.id
    if msg.BOTONES['RETIRO_DOMICILIO'].lower() in texto.lower():
        db.cambiar_estado_usuario(chat_id, est.COORDINACION_DOMICILIO)
        bot.send_message(chat_id, msg.PROCESOS['SOLICITUD_DIRECCION'], reply_markup=types.ReplyKeyboardRemove())
    else:
        db.cambiar_estado_usuario(chat_id, est.CONFIRMACION_SUCURSAL)
        bot.send_message(chat_id, msg.PROCESOS['SOLICITUD_SUCURSAL'], reply_markup=types.ReplyKeyboardRemove(),
                         parse_mode="Markdown")


def procesar_coordinacion_domicilio(bot: TeleBot, message: Message, sesion: Dict[str, Any], texto: str) -> None:
    """
    Procesa la coordinación del retiro a domicilio.
    Registra la dirección y finaliza el trámite.

    Args:
        bot (TeleBot): Instancia del bot de Telegram.
        message (Message): Objeto del mensaje recibido.
        sesion (Dict[str, Any]): Datos de la sesión actual del usuario.
        texto (str): Texto del mensaje del usuario (dirección y horario).
    """
    chat_id = message.chat.id

    hlp.registrar_auditoria("BAJA CON LOGÍSTICA DOMICILIO", sesion, detalle=f"Dirección/Horario: '{texto}'")
    db.desactivar_cliente(sesion['dni'])
    hlp.finalizar_tramite_exitoso(bot, chat_id, msg.FIN_TRAMITE['LOGISTICA_DOMICILIO'])


def procesar_confirmacion_sucursal(bot: TeleBot, message: Message, sesion: Dict[str, Any], texto: str) -> None:
    """
    Procesa la confirmación de entrega en sucursal y finaliza el trámite.

    Args:
        bot (TeleBot): Instancia del bot de Telegram.
        message (Message): Objeto del mensaje recibido.
        sesion (Dict[str, Any]): Datos de la sesión actual del usuario.
        texto (str): Texto del mensaje del usuario (confirmación).
    """
    chat_id = message.chat.id

    hlp.registrar_auditoria("BAJA CON LOGÍSTICA SUCURSAL", sesion)
    db.desactivar_cliente(sesion['dni'])
    hlp.finalizar_tramite_exitoso(bot, chat_id, msg.FIN_TRAMITE['LOGISTICA_SUCURSAL'])