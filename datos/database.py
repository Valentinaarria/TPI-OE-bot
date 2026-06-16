import sqlite3
from faker import Faker
import random
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, Any, Optional, List, Iterator

# La base de datos vive junto al módulo datos/, sin depender del CWD
DB_NAME = str(Path(__file__).resolve().parent / 'gestion_bajas.db')


@contextmanager
def _abrir_conexion() -> Iterator[sqlite3.Connection]:
    """Abre una conexion SQLite con claves foraneas habilitadas."""
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute('PRAGMA foreign_keys = ON;')
        yield conn


def _crear_tablas(cursor: sqlite3.Cursor) -> None:
    """Crea las tablas base del sistema si no existen."""
    cursor.execute('''
                   CREATE TABLE IF NOT EXISTS clientes
                   (
                       dni
                       TEXT
                       PRIMARY
                       KEY,
                       nombre
                       TEXT,
                       activo
                       BOOLEAN,
                       deuda
                       REAL,
                       equipo
                       TEXT,
                       fecha_alta DATE
                   )
                   ''')

    cursor.execute('''
                    CREATE TABLE IF NOT EXISTS ofertas
                    (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        antiguedad_min_meses INTEGER,
                        antiguedad_max_meses INTEGER,
                        descuento_porcentaje INTEGER,
                        descripcion TEXT
                    )
                    ''')

    cursor.execute('''
                     CREATE TABLE IF NOT EXISTS sesiones
                     (
                        chat_id TEXT PRIMARY KEY,
                        estado TEXT,
                        dni TEXT,
                        intentos_dni INTEGER DEFAULT 0,
                        FOREIGN KEY (dni) REFERENCES clientes(dni)
                    )
                    ''')


def _generar_clientes_prueba(cantidad: int = 500) -> List[tuple]:
    """Genera una lista de clientes dummy con datos realistas."""
    fake = Faker('es_ES')
    clientes_prueba = []

    for _ in range(cantidad):
        dni = fake.unique.numerify(text='########')
        nombre = fake.name()
        activo = random.choice([True, False])
        tiene_deuda = activo and random.random() < 0.4  # 40% de los activos tienen deuda
        deuda = round(random.uniform(100, 10000), 2) if tiene_deuda else 0.0
        equipo = random.choice(['Modem Fibra Optica', 'Decodificador TV', 'Ninguno', 'Modem ADSL'])
        fecha_alta = fake.date_between(start_date='-5y', end_date='today').isoformat()
        clientes_prueba.append((dni, nombre, activo, deuda, equipo, fecha_alta))

    return clientes_prueba


def _insertar_ofertas_iniciales(cursor: sqlite3.Cursor) -> None:
    """Inserta el set inicial de ofertas de retencion."""
    ofertas_iniciales = [
        (0, 3, 25, "¡25% de bonificación por los próximos 3 meses!"),
        (4, 11, 35, "¡35% de bonificación por los próximos 6 meses!"),
        (12, 999, 50, "¡50% de bonificación por los próximos 12 meses por ser un cliente fiel!")
    ]
    cursor.executemany('''
                        INSERT INTO ofertas (antiguedad_min_meses, antiguedad_max_meses, descuento_porcentaje, descripcion)
                        VALUES (?, ?, ?, ?)
                        ''', ofertas_iniciales)


def _base_vacia(cursor: sqlite3.Cursor) -> bool:
    """Indica si la tabla principal de clientes aun no tiene datos."""
    cursor.execute('SELECT COUNT(*) FROM clientes')
    return cursor.fetchone()[0] == 0


def _migrar_esquema(cursor: sqlite3.Cursor) -> None:
    """Aplica migraciones incrementales de esquema para bases existentes."""
    cols_sesiones = {fila[1] for fila in cursor.execute('PRAGMA table_info(sesiones)')}
    if 'intentos_dni' not in cols_sesiones:
        cursor.execute('ALTER TABLE sesiones ADD COLUMN intentos_dni INTEGER DEFAULT 0')

    cols_clientes = {fila[1] for fila in cursor.execute('PRAGMA table_info(clientes)')}
    if 'fecha_alta' not in cols_clientes:
        cursor.execute('ALTER TABLE clientes ADD COLUMN fecha_alta DATE')


def iniciar_base_datos(mostrar_logs: bool = True) -> None:
    """
    Crea la estructura de la base de datos, incluyendo las tablas de clientes,
    ofertas y sesiones. Si la base de datos está vacía, la puebla con datos
    de prueba generados por Faker.
    """
    with _abrir_conexion() as conn:
        cursor = conn.cursor()

        _crear_tablas(cursor)
        _migrar_esquema(cursor)

        if _base_vacia(cursor):
            if mostrar_logs:
                print("Base de datos nueva detectada. Inyectando información dummy de prueba...")
            clientes_prueba = _generar_clientes_prueba(cantidad=500)

            cursor.executemany('''
                               INSERT INTO clientes (dni, nombre, activo, deuda, equipo, fecha_alta)
                               VALUES (?, ?, ?, ?, ?, ?)
                               ''', clientes_prueba)

            _insertar_ofertas_iniciales(cursor)
            if mostrar_logs:
                print("¡Información dummy precargada con éxito!")



def cambiar_estado_usuario(chat_id: int, nuevo_estado: str, dni: Optional[str] = None) -> None:
    """
    Crea o actualiza la sesión de un usuario en la base de datos.

    Args:
        chat_id (int): El ID del chat del usuario.
        nuevo_estado (str): El nuevo estado al que transicionará el usuario.
        dni (Optional[str]): El DNI del cliente, si se va a asociar a la sesión.
    """
    with _abrir_conexion() as conn:
        cursor = conn.cursor()

        # La lógica de COALESCE se simplifica. Solo actualizamos el DNI si se provee uno nuevo.
        cursor.execute('''
                       INSERT INTO sesiones (chat_id, estado, dni, intentos_dni)
                       VALUES (?, ?, ?, 0) ON CONFLICT(chat_id) DO
                       UPDATE SET
                           estado = excluded.estado,
                           dni = COALESCE(excluded.dni, sesiones.dni),
                           intentos_dni = 0
                       ''', (str(chat_id), nuevo_estado, dni))


def obtener_sesion(chat_id: int) -> Optional[Dict[str, Any]]:
    """
    Obtiene la sesión activa de un usuario, uniendo los datos de la sesión
    con los datos del cliente asociado.

    Args:
        chat_id (int): El ID del chat del usuario.

    Returns:
        Optional[Dict[str, Any]]: Un diccionario con los datos de la sesión
        y del cliente, o None si no se encuentra la sesión.
    """
    with _abrir_conexion() as conn:
        cursor = conn.cursor()

        # Unimos sesiones y clientes para obtener una vista completa
        query = '''
            SELECT s.estado, s.intentos_dni, c.dni, c.nombre, c.deuda, c.equipo, c.activo, c.fecha_alta
            FROM sesiones s
            LEFT JOIN clientes c ON s.dni = c.dni
            WHERE s.chat_id = ?
        '''
        cursor.execute(query, (str(chat_id),))
        fila = cursor.fetchone()

    if not fila:
        return None

    # Si no hay cliente vinculado aún (ej. en el primer paso), llenamos con Nones
    return {
        'estado': fila[0],
        'intentos_dni': fila[1],
        'dni': fila[2],
        'nombre': fila[3],
        'deuda': fila[4],
        'equipo': fila[5],
        'activo': fila[6],
        'fecha_alta': fila[7]
    }


def eliminar_sesion(chat_id: int) -> None:
    """
    Elimina la sesión de un usuario de la base de datos.

    Args:
        chat_id (int): El ID del chat del usuario.
    """
    with _abrir_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM sesiones WHERE chat_id = ?', (str(chat_id),))


def actualizar_intentos_dni(chat_id: int, intentos: int) -> None:
    """
    Actualiza el contador de intentos de DNI para una sesión.

    Args:
        chat_id (int): El ID del chat del usuario.
        intentos (int): El nuevo número de intentos.
    """
    with _abrir_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute('UPDATE sesiones SET intentos_dni = ? WHERE chat_id = ?', (intentos, str(chat_id)))


def desactivar_cliente(dni: str) -> None:
    """
    Marca a un cliente como inactivo en la base de datos.

    Args:
        dni (str): El DNI del cliente a desactivar.
    """
    with _abrir_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute('UPDATE clientes SET activo = FALSE WHERE dni = ?', (dni,))


def buscar_oferta_por_antiguedad(antiguedad_meses: int) -> Optional[Dict[str, Any]]:
    """

    Busca la mejor oferta disponible para un cliente según su antigüedad en meses.

    Args:
        antiguedad_meses (int): La antigüedad del cliente en meses.

    Returns:
        Optional[Dict[str, Any]]: Un diccionario con la descripción y el
        descuento de la oferta, o None si no se encuentra ninguna.
    """
    with _abrir_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT descripcion, descuento_porcentaje
            FROM ofertas
            WHERE ? >= antiguedad_min_meses AND ? <= antiguedad_max_meses
            ORDER BY descuento_porcentaje DESC
            LIMIT 1
        ''', (antiguedad_meses, antiguedad_meses))
        fila = cursor.fetchone()

    return {'descripcion': fila[0], 'descuento': fila[1]} if fila else None


def buscar_cliente_en_db(dni_buscado: str) -> Optional[Dict[str, Any]]:
    """
    Busca un cliente en la base de datos por su DNI.

    Args:
        dni_buscado (str): El DNI del cliente a buscar.

    Returns:
        Optional[Dict[str, Any]]: Un diccionario con los datos del cliente,
        o None si no se encuentra.
    """
    with _abrir_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT dni, nombre, activo, deuda, equipo, fecha_alta FROM clientes WHERE dni = ?', (str(dni_buscado).strip(),))
        fila = cursor.fetchone()

    return {'dni': fila[0], 'nombre': fila[1], 'activo': fila[2], 'deuda': fila[3], 'equipo': fila[4], 'fecha_alta': fila[5]} if fila else None
