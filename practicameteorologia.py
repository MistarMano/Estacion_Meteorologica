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