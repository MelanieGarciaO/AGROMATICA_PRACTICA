import pandas as pd
import psycopg2
import matplotlib.pyplot as plt
import seaborn as sns
import os
from dotenv import load_dotenv

load_dotenv()  # Cargar archivo .env

# Configurar estilo de gráficos
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 6)
plt.rcParams['font.size'] = 10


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
        print(f"✓ Conexión exitosa a la base de datos '{database}'\n")
        return conn
    except Exception as e:
        print(f"✗ Error al conectar a la base de datos: {e}")
        return None


def leer_datos(conn):
    """
    Lee los datos desde PostgreSQL usando pandas.
    """
    query = """
        SELECT year, doy, t2m, rh2m, fecha
        FROM lecturas
        ORDER BY fecha
    """

    try:
        df = pd.read_sql(query, conn)
        print(f"✓ {len(df)} registros leídos desde la base de datos\n")
        return df
    except Exception as e:
        print(f"✗ Error al leer datos: {e}")
        return None


def analisis_exploratorio(df):
    """
    Muestra análisis exploratorio básico de los datos.
    """
    print("=" * 60)
    print("ANÁLISIS EXPLORATORIO DE DATOS")
    print("=" * 60)

    # Primeros registros
    print("\n📊 PRIMEROS 10 REGISTROS:")
    print(df.head(10).to_string(index=False))

    # Estadísticas descriptivas
    print("\n📈 ESTADÍSTICAS DESCRIPTIVAS:")
    print(df[['t2m', 'rh2m']].describe())

    # Información adicional
    print(f"\n📅 PERÍODO DE DATOS:")
    print(f"   Fecha inicial: {df['fecha'].min()}")
    print(f"   Fecha final: {df['fecha'].max()}")
    print(f"   Total de días: {len(df)}")


def analizar_humedad(df):
    """
    Analiza los días con mayor humedad.
    """
    print("\n" + "=" * 60)
    print("ANÁLISIS DE HUMEDAD")
    print("=" * 60)

    # Top 5 días con mayor humedad
    top_humedad = df.nlargest(5, 'rh2m')[['fecha', 'rh2m', 't2m']]
    print("\n🌧️ TOP 5 DÍAS CON MAYOR HUMEDAD:")
    for idx, row in top_humedad.iterrows():
        print(f"   {row['fecha'].strftime('%Y-%m-%d')} | Humedad: {row['rh2m']:.2f}% | Temp: {row['t2m']:.2f}°C")

    # Promedio de humedad
    humedad_promedio = df['rh2m'].mean()
    print(f"\n📊 Humedad promedio del período: {humedad_promedio:.2f}%")

    # Días con humedad por encima del promedio
    dias_alta_humedad = len(df[df['rh2m'] > humedad_promedio])
    print(f"   Días con humedad > promedio: {dias_alta_humedad} ({dias_alta_humedad / len(df) * 100:.1f}%)")


def analizar_correlacion(df):
    """
    Analiza la correlación entre temperatura y humedad.
    """
    print("\n" + "=" * 60)
    print("ANÁLISIS DE CORRELACIÓN")
    print("=" * 60)

    # Calcular correlación
    correlacion = df['t2m'].corr(df['rh2m'])
    print(f"\n🔗 Correlación entre Temperatura y Humedad: {correlacion:.4f}")

    # Interpretación
    if correlacion < -0.5:
        interpretacion = "NEGATIVA FUERTE (cuando sube la temperatura, baja la humedad)"
    elif correlacion < -0.3:
        interpretacion = "NEGATIVA MODERADA"
    elif correlacion < 0:
        interpretacion = "NEGATIVA DÉBIL"
    elif correlacion < 0.3:
        interpretacion = "POSITIVA DÉBIL"
    elif correlacion < 0.5:
        interpretacion = "POSITIVA MODERADA"
    else:
        interpretacion = "POSITIVA FUERTE (cuando sube la temperatura, sube la humedad)"

    print(f"   Interpretación: {interpretacion}")


def crear_visualizaciones(df):
    """
    Crea gráficos de líneas para visualizar las tendencias.
    """
    print("\n" + "=" * 60)
    print("GENERANDO VISUALIZACIONES")
    print("=" * 60)

    # Crear figura con subplots
    fig, axes = plt.subplots(3, 1, figsize=(14, 10))
    fig.suptitle('Análisis Climático - Guayas (Junio 2024)', fontsize=16, fontweight='bold')

    # Gráfico 1: Temperatura
    axes[0].plot(df['fecha'], df['t2m'], color='#FF6B6B', linewidth=2, marker='o', markersize=4)
    axes[0].set_title('Temperatura a 2 metros (°C)', fontsize=12, fontweight='bold')
    axes[0].set_xlabel('Fecha')
    axes[0].set_ylabel('Temperatura (°C)')
    axes[0].grid(True, alpha=0.3)
    axes[0].axhline(y=df['t2m'].mean(), color='red', linestyle='--',
                    label=f'Promedio: {df["t2m"].mean():.2f}°C', alpha=0.7)
    axes[0].legend()

    # Gráfico 2: Humedad Relativa
    axes[1].plot(df['fecha'], df['rh2m'], color='#4ECDC4', linewidth=2, marker='o', markersize=4)
    axes[1].set_title('Humedad Relativa a 2 metros (%)', fontsize=12, fontweight='bold')
    axes[1].set_xlabel('Fecha')
    axes[1].set_ylabel('Humedad Relativa (%)')
    axes[1].grid(True, alpha=0.3)
    axes[1].axhline(y=df['rh2m'].mean(), color='blue', linestyle='--',
                    label=f'Promedio: {df["rh2m"].mean():.2f}%', alpha=0.7)
    axes[1].legend()

    # Gráfico 3: Ambas variables superpuestas (ejes duales)
    ax3_temp = axes[2]
    ax3_hum = ax3_temp.twinx()

    line1 = ax3_temp.plot(df['fecha'], df['t2m'], color='#FF6B6B', linewidth=2,
                          marker='o', markersize=4, label='Temperatura')
    line2 = ax3_hum.plot(df['fecha'], df['rh2m'], color='#4ECDC4', linewidth=2,
                         marker='s', markersize=4, label='Humedad')

    ax3_temp.set_title('Temperatura vs Humedad Relativa', fontsize=12, fontweight='bold')
    ax3_temp.set_xlabel('Fecha')
    ax3_temp.set_ylabel('Temperatura (°C)', color='#FF6B6B')
    ax3_hum.set_ylabel('Humedad Relativa (%)', color='#4ECDC4')
    ax3_temp.tick_params(axis='y', labelcolor='#FF6B6B')
    ax3_hum.tick_params(axis='y', labelcolor='#4ECDC4')
    ax3_temp.grid(True, alpha=0.3)

    # Combinar leyendas
    lines = line1 + line2
    labels = [l.get_label() for l in lines]
    ax3_temp.legend(lines, labels, loc='upper left')

    # Ajustar layout
    plt.tight_layout()

    # Guardar gráfico
    nombre_archivo = 'analisis_climatico_guayas.png'
    plt.savefig(nombre_archivo, dpi=300, bbox_inches='tight')
    print(f"\n✓ Gráfico guardado como: {nombre_archivo}")

    # Mostrar gráfico
    plt.show()


def main():
    """
    Función principal del script.
    """
    print("=" * 60)
    print("SESIÓN 3: ANÁLISIS Y VISUALIZACIÓN DE DATOS CLIMÁTICOS")
    print("=" * 60)
    print()

    # Configuración de base de datos
    DB_CONFIG = {
        'host': os.getenv('DB_HOST'),
        'database': os.getenv('DB_DATABASE'),
        'user': os.getenv('DB_USER'),
        'password': os.getenv('DB_PASSWORD'),
        'port': os.getenv('DB_PORT')
    }

    # Verificar variables de entorno
    if not all(DB_CONFIG.values()):
        print("✗ Error: Verifica que el archivo .env contenga todas las variables necesarias")
        return

    # 1. Conectar a la base de datos
    print("1️⃣ Conectando a PostgreSQL...")
    conn = conectar_db(**DB_CONFIG)
    if not conn:
        return

    # 2. Leer datos
    print("2️⃣ Leyendo datos desde la base de datos...")
    df = leer_datos(conn)
    if df is None or df.empty:
        print("✗ No se pudieron leer los datos")
        conn.close()
        return

    # 3. Análisis exploratorio
    print("3️⃣ Realizando análisis exploratorio...")
    analisis_exploratorio(df)

    # 4. Análisis de humedad
    print("\n4️⃣ Analizando días con mayor humedad...")
    analizar_humedad(df)

    # 5. Análisis de correlación
    print("\n5️⃣ Analizando correlación temperatura-humedad...")
    analizar_correlacion(df)

    # 6. Crear visualizaciones
    print("\n6️⃣ Creando visualizaciones...")
    crear_visualizaciones(df)

    # Cerrar conexión
    conn.close()
    print("\n" + "=" * 60)
    print("✓ ANÁLISIS COMPLETADO")
    print("=" * 60)


if __name__ == "__main__":
    main()