# Mensajes que detienen o bloquean el flujo normal
ERRORES = {
    'CLIENTE_NO_ACTIVO': (
        "No identificamos un cliente activo con esos datos en nuestro sistema.\n"
        "Te derivamos con un asesor humano. Por favor, aguarda en línea."
    ),
    'SESION_INVALIDA': (
        "Ocurrió un error con el estado de tu trámite. Por favor, reinicia escribiendo /baja."
    ),
    'COMANDO_DESCONOCIDO': (
        "Para iniciar una solicitud de baja, por favor escribe /baja."
    ),
    'MAX_INTENTOS_DNI': (
        "Hemos superado el número máximo de intentos para validar tu DNI. No te preocupes, un representante se pondrá en contacto contigo para continuar el trámite."
    ),
    'OPCION_INVALIDA': "La opción que seleccionaste no es válida. Por favor, utiliza uno de los botones que te hemos proporcionado."
}

# Constantes para botones y opciones
BOTONES = {
    'ACEPTAR_OFERTA': "Sí, acepto la oferta",
    'RECHAZAR_OFERTA': "No, prefiero la baja",
    'RETIRO_DOMICILIO': "Retiro por domicilio",
    'ENTREGA_SUCURSAL': "Entrega en sucursal",
    'CONFIRMAR': "Confirmar"
}

# Mensajes de interacción y solicitud de datos durante las fases
PROCESOS = {
    'BIENVENIDA': (
        "¡Hola! Bienvenido al sistema de gestión de bajas.\n\n"
        "Por favor, ingresa tu número de DNI o número de cliente para comenzar:"
    ),
    'DNI_NO_ENCONTRADO': "DNI no encontrado o inactivo. Por favor, inténtalo de nuevo:",
    'SALUDO_CON_DEUDA': (
        "Cliente verificado de forma exitosa.\nHola, {nombre}.\n\n"
        " Detectamos que registras una deuda pendiente de ${deuda:.2f}.\n\n"
        "Para proceder con la **Baja Condicionada**, por favor indícanos un "
        "número de teléfono de contacto actualizado donde podamos ubicarte:"
    ),
    'SALUDO_CON_OFERTA': (
        "Cliente verificado de forma exitosa.\nHola, {nombre}.\n\n"
        "¡Queremos que te quedes! Analizamos tu antigüedad y tenemos una contraoferta especial para vos:\n\n"
        "**{oferta}**\n\n"
        "¿Te gustaría aceptar esta propuesta para mantener tu servicio?"
    ),
    'SIN_OFERTA': (
        "Cliente verificado de forma exitosa.\nHola, {nombre}.\n\n"
        "Lamentamos informarte que por el momento no tenemos ofertas de retención disponibles para tu cuenta.\n\n"
        "¿Deseas continuar con la baja del servicio?"
    ),
    'SOLICITUD_LOGISTICA': (
        "Detectamos que posees el siguiente equipo vinculado a tu plan: **{equipo}**.\n\n"
        "Para concluir el trámite, selecciona cómo deseas realizar la devolución del equipo:"
    ),
    'SOLICITUD_DIRECCION': (
        "Por favor, confírmanos tu dirección exacta y el horario para el retiro técnico:"
    ),
    'SOLICITUD_SUCURSAL': (
        "Puedes entregar el equipo en cualquiera de nuestras sucursales habilitadas (Centro o Norte).\n\n"
        "Por favor, escribe la palabra **Confirmar** para dar por cerrado el trámite."
    )
}

# Mensajes de despedida y éxito al finalizar un camino
FIN_TRAMITE = {
    'BAJA_CON_DEUDA': (
        "Se ha registrado tu solicitud de baja condicionada de forma automática.\n\n"
        "Un asesor del área de Cobranzas te contactará a la brevedad al teléfono que nos indicaste.\n\n"
        "¡Muchas gracias!"
    ),
    'CLIENTE_RETENIDO': (
        "¡Excelente decisión! Ya aplicamos el beneficio del 50% por 6 meses en nuestro sistema comercial. "
        "¡Gracias por seguir con nosotros!"
    ),
    'AVISO_BAJA_SISTEMA': (
        "Lamentamos que decidas irte. Estamos procesando la baja definitiva del servicio en el sistema principal..."
    ),
    'BAJA_SIN_EQUIPO': (
        "Tu baja ha sido procesada con éxito. Te enviamos el comprobante oficial por email. ¡Hasta luego!"
    ),
    'LOGISTICA_DOMICILIO': (
        "¡Coordinado con éxito! Se ha generado la orden de servicio logístico para el retiro en tu hogar.\n\n"
        "Te enviamos por email el comprobante oficial. ¡Muchas gracias!"
    ),
    'LOGISTICA_SUCURSAL': (
        "Trámite finalizado exitosamente. Recuerda que cuentas con 15 días hábiles para acceder a la sucursal y acercar el equipo.\n\n"
        "Ya hemos enviado el comprobante oficial a tu correo electrónico registrado. ¡Hasta luego!"
    )
}