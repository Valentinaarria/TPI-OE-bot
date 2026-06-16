import logging
from telebot import types, TeleBot
import datos.database as db
import  utils.mensajes as msg
import  procesamiento.estados as est
from datetime import date
from typing import Dict, Any, Optional, Tuple


def registrar_auditoria(tipo_evento: str, sesion: Dict[str, Any], detalle: str = "") -> None:
    """
    Estandariza y registra un evento de auditoría en los logs del sistema.

    Args:
        tipo_evento (str): El tipo de evento a registrar (ej. "CLIENTE_RETENIDO").
        sesion (Dict[str, Any]): La sesión del usuario con sus datos.
        detalle (str, optional): Información adicional para el log.
    """
    nombre = sesion.get('nombre', 'Desconocido')
    dni = sesion.get('dni', 'Desconocido')
    deuda = sesion.get('deuda', 0.0)

    logging.info(f"[{tipo_evento}] Cliente: {nombre} (DNI: {dni}) | Deuda: ${deuda:.2f} | Detalle: {detalle}")


def finalizar_tramite_exitoso(bot: TeleBot, chat_id: int, mensaje_fin: str) -> None:
    """
    Finaliza un trámite de forma exitosa, enviando un mensaje de despedida
    y limpiando la sesión del usuario.

    Args:
        bot (TeleBot): Instancia del bot de Telegram.
        chat_id (int): El ID del chat del usuario.
        mensaje_fin (str): El mensaje de despedida a enviar.
    """
    bot.send_message(chat_id, mensaje_fin, reply_markup=types.ReplyKeyboardRemove())
    db.eliminar_sesion(chat_id)


def derivar_a_humano(bot: TeleBot, chat_id: int, mensaje_error: str) -> None:
    """
    Interrumpe el flujo del bot, notifica al usuario que será derivado a un
    agente humano y limpia la sesión.

    Args:
        bot (TeleBot): Instancia del bot de Telegram.
        chat_id (int): El ID del chat del usuario.
        mensaje_error (str): El mensaje a enviar explicando la derivación.
    """
    bot.send_message(chat_id, mensaje_error, reply_markup=types.ReplyKeyboardRemove())
    db.eliminar_sesion(chat_id)


def iniciar_flujo_deuda(bot: TeleBot, chat_id: int, cliente: Dict[str, Any], deuda: float) -> None:
    """
    Inicia el flujo para un cliente con deuda, cambiando su estado y
    solicitando un número de contacto.

    Args:
        bot (TeleBot): Instancia del bot de Telegram.
        chat_id (int): El ID del chat del usuario.
        cliente (Dict[str, Any]): Diccionario con los datos del cliente.
        deuda (float): El monto de la deuda del cliente.
    """
    db.cambiar_estado_usuario(chat_id, est.REGISTRO_CONTACTO_DEUDA, cliente['dni'])
    texto_enviar = msg.PROCESOS['SALUDO_CON_DEUDA'].format(nombre=cliente['nombre'], deuda=deuda)
    bot.send_message(chat_id, texto_enviar, parse_mode="Markdown")


def _extraer_datos_retencion(
    chat_id: int,
    cliente_o_sesion: Dict[str, Any],
) -> Tuple[str, Optional[str]]:
    """Normaliza nombre/fecha para iniciar retención desde cliente o sesión."""
    if 'dni' in cliente_o_sesion and 'nombre' in cliente_o_sesion:
        db.cambiar_estado_usuario(chat_id, est.EVALUACION_RETENCION, cliente_o_sesion['dni'])
        return cliente_o_sesion['nombre'], cliente_o_sesion.get('fecha_alta')

    return cliente_o_sesion.get('nombre', 'Cliente'), cliente_o_sesion.get('fecha_alta')


def _calcular_antiguedad_meses(fecha_alta_str: Optional[str]) -> int:
    """Calcula la antigüedad en meses; si no hay fecha válida retorna 0."""
    if not fecha_alta_str:
        return 0

    try:
        fecha_alta = date.fromisoformat(fecha_alta_str)
    except (TypeError, ValueError):
        return 0

    hoy = date.today()
    return (hoy.year - fecha_alta.year) * 12 + (hoy.month - fecha_alta.month)


def _armar_respuesta_retencion(nombre: str, oferta: Optional[Dict[str, Any]]) -> Tuple[str, types.ReplyKeyboardMarkup]:
    """Construye el mensaje y teclado de retención según exista oferta."""
    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)

    if oferta:
        markup.add(msg.BOTONES['ACEPTAR_OFERTA'], msg.BOTONES['RECHAZAR_OFERTA'])
        texto_enviar = msg.PROCESOS['SALUDO_CON_OFERTA'].format(nombre=nombre, oferta=oferta['descripcion'])
    else:
        markup.add(msg.BOTONES['RECHAZAR_OFERTA'])
        texto_enviar = msg.PROCESOS['SIN_OFERTA'].format(nombre=nombre)

    return texto_enviar, markup


def iniciar_flujo_retencion(bot: TeleBot, chat_id: int, cliente_o_sesion: Dict[str, Any], deuda: float) -> None:
    """
    Inicia el flujo de retención para un cliente sin deuda. Calcula la
    antigüedad, busca una oferta y la presenta.

    Args:
        bot (TeleBot): Instancia del bot de Telegram.
        chat_id (int): El ID del chat del usuario.
        cliente_o_sesion (Dict[str, Any]): Puede ser un diccionario de cliente
            o de sesión.
        deuda (float): El monto de la deuda (debería ser 0).
    """
    _ = deuda  # Se conserva por compatibilidad de interfaz.

    nombre, fecha_alta_str = _extraer_datos_retencion(chat_id, cliente_o_sesion)
    antiguedad_meses = _calcular_antiguedad_meses(fecha_alta_str)
    oferta = db.buscar_oferta_por_antiguedad(antiguedad_meses)
    texto_enviar, markup = _armar_respuesta_retencion(nombre, oferta)

    bot.send_message(chat_id, texto_enviar, reply_markup=markup, parse_mode="Markdown")


def iniciar_flujo_baja_definitiva(bot: TeleBot, chat_id: int, sesion: Dict[str, Any]) -> None:
    """
    Inicia el proceso final de baja, notificando al usuario y evaluando
    la necesidad de logística de equipos.

    Args:
        bot (TeleBot): Instancia del bot de Telegram.
        chat_id (int): El ID del chat del usuario.
        sesion (Dict[str, Any]): La sesión del usuario.
    """
    # 1. Avisamos la acción del sistema
    bot.send_message(chat_id, msg.FIN_TRAMITE['AVISO_BAJA_SISTEMA'], reply_markup=types.ReplyKeyboardRemove())

    # 2. Delegamos inmediatamente la decisión logística a otra función especializada
    evaluar_hardware_y_transicionar(bot, chat_id, sesion)


def evaluar_hardware_y_transicionar(bot: TeleBot, chat_id: int, sesion: Dict[str, Any]) -> None:
    """
    Evalúa si el cliente tiene equipos en comodato y lo dirige al flujo de
    logística o finaliza la baja directamente.

    Args:
        bot (TeleBot): Instancia del bot de Telegram.
        chat_id (int): El ID del chat del usuario.
        sesion (Dict[str, Any]): La sesión del usuario.
    """
    equipo = sesion.get('equipo', 'Ninguno')


    if equipo and equipo.lower() != 'ninguno':
        db.cambiar_estado_usuario(chat_id, est.SELECCION_LOGISTICA, sesion['dni'])

        markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
        markup.add(msg.BOTONES['RETIRO_DOMICILIO'], msg.BOTONES['ENTREGA_SUCURSAL'])

        texto_enviar = msg.PROCESOS['SOLICITUD_LOGISTICA'].format(equipo=equipo)
        bot.send_message(chat_id, texto_enviar, reply_markup=markup, parse_mode="Markdown")


    else:
        registrar_auditoria("BAJA EXITOSA SIN EQUIPOS", sesion)
        db.desactivar_cliente(sesion['dni'])
        finalizar_tramite_exitoso(bot, chat_id, msg.FIN_TRAMITE['BAJA_SIN_EQUIPO'])

def manejar_retencion_exitosa(bot: TeleBot, chat_id: int, sesion: Dict[str, Any]) -> None:
    """
    Maneja el caso en que un cliente acepta la oferta de retención.
    Registra el evento y finaliza el trámite.

    Args:
        bot (TeleBot): Instancia del bot de Telegram.
        chat_id (int): El ID del chat del usuario.
        sesion (Dict[str, Any]): La sesión del usuario.
    """
    registrar_auditoria("CLIENTE RETENIDO", sesion)
    finalizar_tramite_exitoso(bot, chat_id, msg.FIN_TRAMITE['CLIENTE_RETENIDO'])
