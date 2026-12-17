"""Estación meteorológica con Open-Meteo.

El programa localiza varias ciudades (servicio de geocoding), descarga su
previsión del tiempo de los próximos siete días, organiza los datos en
estructuras propias (diccionarios, listas y tuplas), muestra un informe por
consola y genera dos gráficos con matplotlib (comparativa de temperaturas
medias y detalle de la ciudad más cálida).
"""

import requests
import matplotlib.pyplot as plt

GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
PREVISION = "https://api.open-meteo.com/v1/forecast"
CIUDADES_INICIALES = ["Santiago de Compostela", "Madrid", "Barcelona", "Sevilla", "Bilbao"]
DIAS_PREVISION = 7
MAX_CIUDADES = 8
DESCRIPCION_TIEMPO = {
    0: "Despejado",
    1: "Mayormente despejado",
    2: "Parcialmente nuboso",
    3: "Nublado",
    45: "Niebla",
    51: "Llovizna",
    61: "Lluvia débil",
    63: "Lluvia moderada",
    65: "Lluvia fuerte",
    80: "Chubascos",
    95: "Tormenta",
}


def normalizar_ciudades(texto):
    """Convierte un texto con nombres separados por comas en una lista limpia

    Parámetros:
    texto (str): nombres de ciudades separados por comas
    Devuelve:
    list[str]: nombres sin espacios sobrantes, en minúsculas, sin
    cadenas vacías y sin repetidos
    """
    nombres = []
    for trozo in texto.split(","):
        nombre = trozo.strip().lower()
        if nombre != "" and nombre not in nombres:
            nombres.append(nombre)
    return nombres


def combinar_ciudades(iniciales, nuevas):
    """Añade las ciudades nuevas a las iniciales sin repetir y respetando el máximo

    Parámetros:
    iniciales (list[str]): ciudades de partida
    nuevas (list[str]): ciudades normalizadas que se quieren añadir
    Devuelve:
    list[str]: lista final, con un máximo de MAX_CIUDADES elementos
    """
    resultado = list(iniciales)
    minusculas = []
    for nombre in resultado:
        minusculas.append(nombre.lower())
    for nombre in nuevas:
        if len(resultado) >= MAX_CIUDADES:
            break
        if nombre.lower() not in minusculas:
            resultado.append(nombre)
            minusculas.append(nombre.lower())
    return resultado


def buscar_ciudad(nombre):
    """Localiza una ciudad con el servicio de geocoding

    Parámetros:
    nombre (str): nombre de la ciudad
    Devuelve:
    dict | None: datos de la primera coincidencia, o None si no existe,
    el estado no es 200 o falla la conexión
    """
    parametros = {"name": nombre, "count": 1, "language": "es"}
    try:
        respuesta = requests.get(GEOCODING, params=parametros, timeout=10)
        if respuesta.status_code != 200:
            return None
        datos = respuesta.json()
        if "results" in datos and len(datos["results"]) > 0:
            return datos["results"][0]
        return None
    except requests.exceptions.RequestException:
        return None


def descargar_prevision(latitud, longitud):
    """Descarga la previsión diaria de una localización

    Parámetros:
    latitud (float): latitud de la ciudad
    longitud (float): longitud de la ciudad
    Devuelve:
    dict | None: respuesta del servicio convertida con .json(), o None si
    la respuesta no es correcta o falla la conexión
    """
    parametros = {
        "latitude": latitud,
        "longitude": longitud,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "auto",
        "forecast_days": DIAS_PREVISION,
    }
    try:
        respuesta = requests.get(PREVISION, params=parametros, timeout=10)
        if respuesta.status_code != 200:
            return None
        datos = respuesta.json()
        if "daily" not in datos:
            return None
        return datos
    except requests.exceptions.RequestException:
        return None


def formatear_fecha(fecha_iso):
    """Convierte una fecha ISO en formato día/mes/año

    Parámetros:
    fecha_iso (str): fecha como "2026-10-15"
    Devuelve:
    str: la fecha como "15/10/2026"
    """
    partes = fecha_iso.split("-")
    return partes[2] + "/" + partes[1] + "/" + partes[0]


def construir_ficha(ciudad, prevision):
    """Crea la ficha propia de una ciudad a partir de las respuestas de la API

    Parámetros:
    ciudad (dict): resultado de buscar_ciudad()
    prevision (dict): resultado de descargar_prevision()
    Devuelve:
    dict: ficha con "nombre", "pais", "region", "coordenadas" (tupla) y
    "dias" (lista de diccionarios, uno por día)
    """
    diario = prevision["daily"]
    dias = []
    for i in range(len(diario["time"])):
        codigo = diario["weather_code"][i]
        dia = {
            "fecha": formatear_fecha(diario["time"][i]),
            "tmax": diario["temperature_2m_max"][i],
            "tmin": diario["temperature_2m_min"][i],
            "lluvia": diario["precipitation_sum"][i],
            "tiempo": DESCRIPCION_TIEMPO.get(codigo, "Sin descripción"),
        }
        dias.append(dia)
    ficha = {
        "nombre": ciudad.get("name", "Desconocida"),
        "pais": ciudad.get("country", "Desconocido"),
        "region": ciudad.get("admin1", ""),
        "coordenadas": (round(ciudad["latitude"], 2), round(ciudad["longitude"], 2)),
        "dias": dias,
    }
    return ficha


def temperatura_media(ficha):
    """Calcula la temperatura media de la semana

    Parámetros:
    ficha (dict): ficha de una ciudad
    Devuelve:
    float: media de las medias diarias, con un decimal
    """
    suma = 0
    for dia in ficha["dias"]:
        suma += (dia["tmax"] + dia["tmin"]) / 2
    return round(suma / len(ficha["dias"]), 1)


def extremos_semana(ficha):
    """Obtiene las temperaturas extremas de la semana

    Parámetros:
    ficha (dict): ficha de una ciudad
    Devuelve:
    tuple: la mínima más baja y la máxima más alta
    """
    minima = ficha["dias"][0]["tmin"]
    maxima = ficha["dias"][0]["tmax"]
    for dia in ficha["dias"]:
        if dia["tmin"] < minima:
            minima = dia["tmin"]
        if dia["tmax"] > maxima:
            maxima = dia["tmax"]
    return (minima, maxima)


def lluvia_total(ficha):
    """Suma la lluvia acumulada en la semana

    Parámetros:
    ficha (dict): ficha de una ciudad
    Devuelve:
    float: milímetros totales, con un decimal
    """
    total = 0
    for dia in ficha["dias"]:
        total += dia["lluvia"]
    return round(total, 1)


def agrupar_por_tiempo(ficha):
    """Agrupa las fechas de la ficha según la descripción del tiempo

    Parámetros:
    ficha (dict): ficha de una ciudad
    Devuelve:
    dict: descripción del tiempo y lista de fechas en que se da
    """
    grupos = {}
    for dia in ficha["dias"]:
        if dia["tiempo"] not in grupos:
            grupos[dia["tiempo"]] = []
        grupos[dia["tiempo"]].append(dia["fecha"])
    return grupos


def ranking(ciudades):
    """Ordena las ciudades de mayor a menor temperatura media

    Parámetros:
    ciudades (list[dict]): lista de fichas
    Devuelve:
    list[dict]: nueva lista de fichas ordenada
    """
    return sorted(ciudades, key=temperatura_media, reverse=True)


def buscar_dias(ficha, texto):
    """Busca los días cuya descripción del tiempo contiene un texto

    Parámetros:
    ficha (dict): ficha de la ciudad donde buscar
    texto (str): fragmento de la descripción
    Devuelve:
    tuple: (hay_resultados, lista_de_dias), con un booleano y la lista de
    diccionarios de los días encontrados
    """
    buscado = texto.strip().lower()
    encontrados = []
    for dia in ficha["dias"]:
        if buscado in dia["tiempo"].lower():
            encontrados.append(dia)
    return (len(encontrados) > 0, encontrados)


def color_temperatura(temperatura):
    """Elige un color de matplotlib según la temperatura

    Parámetros:
    temperatura (float): temperatura en °C
    Devuelve:
    str: "red" (>=30), "orange" (>=20), "green" (>=10) o "deepskyblue"
    """
    if temperatura >= 30:
        return "red"
    if temperatura >= 20:
        return "orange"
    if temperatura >= 10:
        return "green"
    return "deepskyblue"


def grafico_comparativo(ciudades):
    """Dibuja y guarda el diagrama de barras con la temperatura media por ciudad

    Parámetros:
    ciudades (list[dict]): fichas de las ciudades
    Devuelve:
    None. Guarda la figura como comparativa.png
    """
    nombres = []
    medias = []
    colores = []
    for ficha in ranking(ciudades):
        media = temperatura_media(ficha)
        nombres.append(ficha["nombre"])
        medias.append(media)
        colores.append(color_temperatura(media))

    plt.figure(figsize=(10, 6))
    plt.bar(nombres, medias, color=colores)
    plt.title("Temperatura media de la semana por ciudad")
    plt.ylabel("Temperatura media (°C)")
    plt.xticks(rotation=20, ha="right")
    plt.tight_layout()
    plt.savefig("comparativa.png")


def grafico_detalle(ficha):
    """Dibuja y guarda el detalle semanal de una ciudad.

    Muestra las temperaturas máxima (roja) y mínima (azul) como líneas y la
    lluvia diaria como barras sobre un segundo eje vertical.

    Parámetros:
    ficha (dict): ficha de la ciudad
    Devuelve:
    None. Guarda la figura como detalle_<nombre de la ciudad>.png
    """
    fechas = []
    tmax = []
    tmin = []
    lluvia = []
    for dia in ficha["dias"]:
        fechas.append(dia["fecha"][:5])
        tmax.append(dia["tmax"])
        tmin.append(dia["tmin"])
        lluvia.append(dia["lluvia"])

    latitud, longitud = ficha["coordenadas"]
    lugar = ficha["pais"]
    if ficha["region"] != "":
        lugar = ficha["region"] + ", " + ficha["pais"]

    fig, eje = plt.subplots(figsize=(10, 6))
    eje_lluvia = eje.twinx()
    eje_lluvia.bar(fechas, lluvia, color="tab:blue", alpha=0.3, label="Lluvia (mm)")
    eje_lluvia.set_ylabel("Lluvia (mm)")
    eje.plot(fechas, tmax, color="red", marker="o", label="Máxima (°C)")
    eje.plot(fechas, tmin, color="blue", marker="o", label="Mínima (°C)")
    eje.set_ylabel("Temperatura (°C)")

    eje.set_zorder(eje_lluvia.get_zorder() + 1)
    eje.patch.set_visible(False)

    manejadores1, etiquetas1 = eje.get_legend_handles_labels()
    manejadores2, etiquetas2 = eje_lluvia.get_legend_handles_labels()
    eje.legend(manejadores1 + manejadores2, etiquetas1 + etiquetas2, loc="upper right")

    eje.set_title(f"{ficha['nombre']} ({lugar}) · {latitud}, {longitud}")
    fig.tight_layout()
    nombre_archivo = ficha["nombre"].lower().replace(" ", "_")
    fig.savefig("detalle_" + nombre_archivo + ".png")


def mostrar_ranking(ciudades_ordenadas):
    """Imprime el ranking de ciudades, una línea por ciudad

    Parámetros:
    ciudades_ordenadas (list[dict]): fichas ya ordenadas por ranking()
    Devuelve:
    None
    """
    print("Ranking por temperatura media de la semana")
    posicion = 1
    for ficha in ciudades_ordenadas:
        minima, maxima = extremos_semana(ficha)
        print(
            f"{posicion}. {ficha['nombre'].ljust(24)}"
            f"media {temperatura_media(ficha)} °C | mín {minima} | máx {maxima} "
            f"| lluvia {lluvia_total(ficha)} mm"
        )
        posicion += 1


def dia_mas_lluvioso(ficha):
    """Obtiene el día con más lluvia de la semana

    Parámetros:
    ficha (dict): ficha de una ciudad
    Devuelve:
    tuple: (fecha, milímetros) del día más lluvioso
    """
    mejor = ficha["dias"][0]
    for dia in ficha["dias"]:
        if dia["lluvia"] > mejor["lluvia"]:
            mejor = dia
    return (mejor["fecha"], mejor["lluvia"])


def mostrar_resumen(ciudades_ordenadas, no_encontradas):
    """Imprime el resumen final del informe.

    Parámetros:
    ciudades_ordenadas (list[dict]): fichas ordenadas por ranking()
    no_encontradas (list[str]): nombres que no se pudieron obtener
    Devuelve:
    None
    """
    mas_calida = ciudades_ordenadas[0]
    mas_fria = ciudades_ordenadas[-1]
    mas_lluviosa = ciudades_ordenadas[0]
    for ficha in ciudades_ordenadas:
        if lluvia_total(ficha) > lluvia_total(mas_lluviosa):
            mas_lluviosa = ficha
    fecha_lluvia, mm_lluvia = dia_mas_lluvioso(mas_lluviosa)

    print(f"Obtenidas: {len(ciudades_ordenadas)} | No encontradas: {no_encontradas}")
    print(
        f"Más cálida: {mas_calida['nombre']} ({temperatura_media(mas_calida)} °C) | "
        f"Más fría: {mas_fria['nombre']} ({temperatura_media(mas_fria)} °C)"
    )
    print(
        f"Más lluviosa: {mas_lluviosa['nombre']} ({lluvia_total(mas_lluviosa)} mm) | "
        f"Día más lluvioso: {fecha_lluvia} ({mm_lluvia} mm)"
    )
    grupos = agrupar_por_tiempo(mas_calida)
    for tiempo in grupos:
        print(f"{tiempo}: {', '.join(grupos[tiempo])}")


def main():
    """Ejecuta el programa completo: entrada, descarga, informe y gráficos"""

    texto = input(
        "¿Quieres añadir más ciudades? "
        "Escribe sus nombres separados por comas (o Enter): "
    )
    nombres = combinar_ciudades(CIUDADES_INICIALES, normalizar_ciudades(texto))

    ciudades = []
    no_encontradas = []
    for nombre in nombres:
        ciudad = buscar_ciudad(nombre)
        prevision = None
        if ciudad is not None:
            prevision = descargar_prevision(ciudad["latitude"], ciudad["longitude"])
        if ciudad is not None and prevision is not None:
            ciudades.append(construir_ficha(ciudad, prevision))
        else:
            no_encontradas.append(nombre)
            print(f"AVISO: no se ha podido obtener la previsión de '{nombre}'")

    if len(ciudades) == 0:
        print("ERROR: no se ha podido obtener ninguna ciudad.")
        return

    ordenadas = ranking(ciudades)
    mostrar_ranking(ordenadas)

    busqueda = input("Fragmento del tiempo a buscar en la ciudad más cálida (p. ej. nubo): ")
    hay_resultados, dias_encontrados = buscar_dias(ordenadas[0], busqueda)
    if hay_resultados:
        fechas = []
        for dia in dias_encontrados:
            fechas.append(dia["fecha"])
        print(f"Búsqueda «{busqueda}» en {ordenadas[0]['nombre']}: "
              f"{len(dias_encontrados)} día(s) → {', '.join(fechas)}")
    else:
        print(f"AVISO: no hay días con «{busqueda}» en {ordenadas[0]['nombre']}")

    mostrar_resumen(ordenadas, no_encontradas)

    grafico_comparativo(ciudades)
    grafico_detalle(ordenadas[0])
    plt.show()


if __name__ == "__main__":
    main()