# Bot de Gestión de Bajas

Este proyecto es un bot de Telegram diseñado para automatizar el proceso de solicitud de baja de un servicio. El bot guía al usuario a través de diferentes fases, desde la identificación inicial hasta la coordinación logística para la devolución de equipos, si es necesario.

## Diagramas del proceso

### Proceso actual (AS-IS)

![Diagrama AS-IS](diagramas/tpi-organizacion-as-is.png)

[Descargar/abrir BPM AS-IS](diagramas/tpi-organizacion-as-is.bpm)

### Proceso propuesto

![Diagrama propuesto](diagramas/tpi-organizacion.png)

[Descargar/abrir BPM propuesto](diagramas/tpi-organizacion.bpm)

## Jerarquía del Proyecto

El proyecto está estructurado en los siguientes directorios:

-   `datos/`: Contiene todo lo relacionado con la base de datos.
    -   `database.py`: Define la estructura de la base de datos, la creación de tablas y las funciones para interactuar con ella.
-   `procesamiento/`: Contiene la lógica principal del bot.
    -   `main.py`: Es el punto de entrada de la aplicación. Contiene el token del bot, el mapeo de estados y el manejador de mensajes.
    -   `flujo.py`: Contiene las funciones que se ejecutan en cada estado del flujo de la conversación.
    -   `estados.py`: Define los diferentes estados por los que puede pasar el usuario en su interacción con el bot.
-   `utils/`: Contiene utilidades y helpers.
    -   `helpers.py`: Contiene funciones auxiliares que son utilizadas en diferentes partes del proyecto.
    -   `mensajes.py`: Centraliza todos los mensajes que el bot envía al usuario, así como el texto de los botones.

## Despliegue

Para desplegar el bot, sigue estos pasos:

1.  **Clona el repositorio:**
    ```bash
    git clone <url-del-repositorio>
    ```
2.  **Crea un entorno virtual:**
    ```bash
    python -m venv .venv
    ```
3.  **Activa el entorno virtual:**
    -   En Windows:
        ```bash
        .venv\Scripts\activate
        ```
    -   En macOS y Linux:
        ```bash
        source .venv/bin/activate
        ```
4.  **Instala las dependencias:**
    ```bash
    pip install -r requirements.txt
    ```
5.  **Configura el token del bot en una variable de entorno:**
    -   En macOS y Linux:
        ```bash
        export TELEGRAM_BOT_TOKEN="<tu_token>"
        ```
    -   En Windows (PowerShell):
        ```bash
        $env:TELEGRAM_BOT_TOKEN="<tu_token>"
        ```
6.  **Genera la base de datos inicial (tablas + datos dummy):**
    ```bash
    python -c "import datos.database as db; db.iniciar_base_datos()"
    ```
    Esto crea `datos/gestion_bajas.db` si no existe.

7.  **Inicia el bot:**
    ```bash
    python procesamiento/main.py
    ```

### Regenerar base desde cero

Si querés volver a crear la base completa (por ejemplo, para pruebas):

En macOS y Linux:

```bash
rm datos/gestion_bajas.db
python -c "import datos.database as db; db.iniciar_base_datos()"
```

En Windows (PowerShell):

```bash
Remove-Item datos\gestion_bajas.db
python -c "import datos.database as db; db.iniciar_base_datos()"
```

> Nota: al iniciar `procesamiento/main.py`, también se ejecuta `iniciar_base_datos()`. El paso de generación manual te permite validar la base antes de levantar el bot.

### Comandos rápidos por sistema operativo

Si ya clonaste el proyecto y querés levantar todo rápido:

macOS y Linux:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export TELEGRAM_BOT_TOKEN="<tu_token>"
python -c "import datos.database as db; db.iniciar_base_datos()"
python procesamiento/main.py
```

Windows (PowerShell):

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:TELEGRAM_BOT_TOKEN="<tu_token>"
python -c "import datos.database as db; db.iniciar_base_datos()"
python procesamiento/main.py
```

## Pruebas

Para ejecutar las pruebas automatizadas de base de datos:

```bash
python -m unittest discover -s tests -v
```

## Probar rápido con DNIs de ejemplo

Como los datos dummy se generan aleatoriamente al crear la base, los DNIs cambian en cada regeneración.

Para obtener 5 DNIs de clientes activos **sin deuda** (flujo de retención):

```bash
python -c "import sqlite3, datos.database as db; c=sqlite3.connect(db.DB_NAME); rows=c.execute('SELECT dni, nombre FROM clientes WHERE activo=1 AND deuda=0 LIMIT 5').fetchall(); [print(f'{dni} - {nombre}') for dni, nombre in rows]; c.close()"
```

Para obtener 5 DNIs de clientes activos **con deuda** (flujo de cobranzas):

```bash
python -c "import sqlite3, datos.database as db; c=sqlite3.connect(db.DB_NAME); rows=c.execute('SELECT dni, nombre, deuda FROM clientes WHERE activo=1 AND deuda>0 LIMIT 5').fetchall(); [print(f'{dni} - {nombre} - ${deuda}') for dni, nombre, deuda in rows]; c.close()"
```

## Estructura de la Base de Datos

La base de datos (`datos/gestion_bajas.db`) consta de tres tablas principales:

-   **`clientes`**: Almacena la información de los clientes.
    -   `dni` (TEXT, PRIMARY KEY): DNI del cliente.
    -   `nombre` (TEXT): Nombre del cliente.
    -   `activo` (BOOLEAN): Indica si el cliente está activo (True o False).
    -   `deuda` (REAL): Deuda pendiente del cliente.
    -   `equipo` (TEXT): Equipo en comodato que posee el cliente.
    -   `fecha_alta` (DATE): Fecha de alta del cliente.
-   **`ofertas`**: Almacena las ofertas de retención disponibles.
    -   `id` (INTEGER, PRIMARY KEY): Identificador único de la oferta.
    -   `antiguedad_min_meses` (INTEGER): Antigüedad mínima en meses para aplicar la oferta.
    -   `antiguedad_max_meses` (INTEGER): Antigüedad máxima en meses para aplicar la oferta.
    -   `descuento_porcentaje` (INTEGER): Porcentaje de descuento de la oferta.
    -   `descripcion` (TEXT): Texto descriptivo de la oferta.
-   **`sesiones`**: Guarda el estado actual de la conversación de cada usuario.
    -   `chat_id` (TEXT, PRIMARY KEY): ID del chat de Telegram.
    -   `estado` (TEXT): Estado actual en el flujo de la conversación.
    -   `dni` (TEXT, FOREIGN KEY): DNI del cliente asociado a la sesión.
    -   `intentos_dni` (INTEGER): Contador de intentos fallidos de identificación.

## Estados Disponibles

El bot utiliza una máquina de estados para gestionar el flujo de la conversación. Los estados disponibles son:

-   `IDENTIFICACION_CLIENTE`: El bot solicita al usuario su DNI.
-   `REGISTRO_CONTACTO_DEUDA`: Si el cliente tiene deuda, se le solicita un número de teléfono de contacto.
-   `EVALUACION_RETENCION`: Si el cliente no tiene deuda, se le ofrece una oferta de retención.
-   `SELECCION_LOGISTICA`: Si el cliente decide darse de baja y tiene equipos que devolver, se le pregunta cómo quiere hacerlo.
-   `COORDINACION_DOMICILIO`: Si el cliente elige la devolución a domicilio, se le pide su dirección.
-   `CONFIRMACION_SUCURSAL`: Si el cliente elige la devolución en sucursal, se le pide que confirme.
