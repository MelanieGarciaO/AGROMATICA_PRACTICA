import pandas as pd
import psycopg2
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()  # Cargar archivo .env


def leer_csv_clima(ruta_archivo):
    """
    Lee el archivo CSV de NASA POWER saltando el header automáticamente.
    """
    # Encontrar la línea donde empiezan los datos (buscar "YEAR,DOY")
    header_line = 0
    with open(ruta_archivo, 'r') as f:
        for i, line in enumerate(f):
            if line.strip().startswith('YEAR'):
                header_line = i
                break

    print(f"   Línea de encabezado encontrada en: {header_line}")

    # Leer el CSV desde la línea correcta
    df = pd.read_csv(ruta_archivo, skiprows=header_line)

    # Mostrar las primeras columnas para debug
    print(f"   Columnas encontradas: {list(df.columns)}")
    print(f"   Primeras filas:")
    print(df.head(3))

    # Reemplazar valores -999 (dato faltante) con None
    df = df.replace(-999, None)

    # Calcular la fecha a partir de year y DOY
    df['fecha'] = df.apply(
        lambda row: datetime(int(row['YEAR']), 1, 1) + timedelta(days=int(row['DOY']) - 1),
        axis=1
    )

    return df


def conectar_db(host, database, user, password, port):
    """
    Establece conexión con PostgreSQL.
    """
    try:
        conn = psycopg2.connect(
            host=host,
            database=database,
            user=user,
            password=password,
            port=port
        )
        print(f"✓ Conexión exitosa a la base de datos '{database}'")
        return conn
    except Exception as e:
        print(f"✗ Error al conectar a la base de datos: {e}")
        return None


def insertar_datos(conn, df):
    """
    Inserta los datos del DataFrame en la tabla lecturas.
    """
    cursor = conn.cursor()
    registros_insertados = 0
    registros_duplicados = 0

    try:
        for index, row in df.iterrows():
            try:
                cursor.execute("""
                    INSERT INTO lecturas (year, doy, t2m, rh2m, fecha)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    int(row['YEAR']),
                    int(row['DOY']),
                    float(row['T2M']) if pd.notna(row['T2M']) else None,
                    float(row['RH2M']) if pd.notna(row['RH2M']) else None,
                    row['fecha']
                ))
                registros_insertados += 1

                # Commit cada 10 registros para evitar problemas
                if registros_insertados % 10 == 0:
                    conn.commit()

            except psycopg2.IntegrityError:
                # Registro duplicado (ya existe)
                conn.rollback()
                registros_duplicados += 1
                continue
            except Exception as e:
                print(f"   ✗ Error en fila {index}: {e}")
                conn.rollback()
                continue

        conn.commit()
        print(f"\n✓ Datos cargados exitosamente:")
        print(f"  - Registros insertados: {registros_insertados}")
        if registros_duplicados > 0:
            print(f"  - Registros duplicados omitidos: {registros_duplicados}")

    except Exception as e:
        conn.rollback()
        print(f"✗ Error al insertar datos: {e}")
    finally:
        cursor.close()


def verificar_carga(conn):
    """
    Verifica que los datos se hayan cargado correctamente.
    """
    cursor = conn.cursor()

    try:
        # Contar registros
        cursor.execute("SELECT COUNT(*) FROM lecturas")
        total = cursor.fetchone()[0]

        print(f"Total de registros: {total}")
    except Exception as e:
        print(f"✗ Error al verificar datos: {e}")
    finally:
        cursor.close()


def main():
    """
    Función principal del script.
    """
    print("=== CARGA DE DATOS CLIMÁTICOS A POSTGRESQL ===\n")

    # Configuración
    RUTA_CSV = 'datos_guayas.csv'  # Ajustar si está en otra ubicación
    DB_CONFIG = {
        'host': os.getenv('DB_HOST'),
        'database': os.getenv('DB_DATABASE'),
        'user': os.getenv('DB_USER'),
        'password': os.getenv('DB_PASSWORD'),
        'port': os.getenv('DB_PORT')
    }

    # Verificar que las variables de entorno estén cargadas
    if not all(DB_CONFIG.values()):
        print("✗ Error: Verifica que el archivo .env contenga todas las variables necesarias:")
        print("  DB_HOST, DB_DATABASE, DB_USER, DB_PASSWORD, DB_PORT")
        return

    # 1. Leer CSV
    print(f"1. Leyendo archivo CSV: {RUTA_CSV}")
    try:
        df = leer_csv_clima(RUTA_CSV)
        print(f"   ✓ {len(df)} registros leídos exitosamente")
    except Exception as e:
        print(f"   ✗ Error al leer CSV: {e}")
        import traceback
        traceback.print_exc()
        return

    # 2. Conectar a la base de datos
    print(f"\n2. Conectando a PostgreSQL...")
    conn = conectar_db(**DB_CONFIG)
    if not conn:
        return

    # 3. Insertar datos
    print(f"\n3. Insertando datos en la tabla 'lecturas'...")
    insertar_datos(conn, df)

    # 4. Verificar carga
    print(f"\n4. Verificando datos cargados...")
    verificar_carga(conn)

    # 5. Cerrar conexión
    conn.close()
    print(f"\n✓ Conexión cerrada. Proceso completado.")


if __name__ == "__main__":
    main()