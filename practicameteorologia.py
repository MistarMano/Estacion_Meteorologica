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