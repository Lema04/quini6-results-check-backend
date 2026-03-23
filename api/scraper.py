import requests
import bs4
import re
from datetime import datetime

def obtener_ultimo_sorteo():
    resultados = []
    pozo_extra = []
    url = "https://www.quini-6-resultados.com.ar/"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://www.google.com.ar/"
    }
    try:
        response = requests.get(url, headers=headers, timeout=20)
        response.raise_for_status()

    except requests.RequestException as e:
        print(f"Error fetching the webpage: {e}")
        return {}
    
    soup = bs4.BeautifulSoup(response.text, 'html.parser')

    parrafo_fecha = soup.find("p", class_="lead").getText()
    regex_fecha = r"\d{2}/\d{2}/\d{4}"
    fecha = re.search(regex_fecha, parrafo_fecha).group()

    tabla = soup.find("table", class_="table text-center")
    titulos = tabla.find_all("span", class_="sorteo")
    numeros = tabla.find_all("td", class_="nro")

    for i in range(len(titulos)):
        titulo = titulos[i].getText().capitalize()
        numeros_sorteados = numeros[i].getText().split(" - ")
        if titulo != "Siempre sale":
            pozo_extra += numeros_sorteados
        if i == (len(titulos) - 1):
            pozo_extra = [x for x in pozo_extra]
        resultados.append({
            "titulo":titulo,
            "numeros": numeros_sorteados
        })

    pozo_extra = list(set(pozo_extra))
    pozo_extra.sort(key=int)

    resultados.append({
        "titulo": "Pozo extra",
        "numeros": pozo_extra
    })
    
    data = {
        "fecha": fecha,
        "resultados": resultados
    }
    return data

def comparar_jugada(jugada_usuario):
    quini = []
    data = obtener_ultimo_sorteo()
    resultados = data.get("resultados", [])
    
    for resultado in resultados:
        aciertos = set(jugada_usuario).intersection(set(resultado['numeros']))
        quini.append({
            "titulo": resultado["titulo"],
            "aciertos": list(aciertos),
            "cantidad_aciertos": len(aciertos),
            "jugada": jugada_usuario,
            "numeros_sorteados": resultado["numeros"],
        })
    return quini

def ultimo_sorteo():
    resultados = []
    pozo_extra = []
    categorias = {
        "Tradicional": 1,
        "La segunda": 2,
        "Revancha": 3,
        "Siempre sale": 4,
        "Pozo extra": 5
    }
    url = "https://www.quini-6-resultados.com.ar/"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://www.google.com.ar/"
    }
    try:
        response = requests.get(url, headers=headers, timeout=20)
        response.raise_for_status()

    except requests.RequestException as e:
        print(f"Error fetching the webpage: {e}")
        return None, None, None, None
    
    soup = bs4.BeautifulSoup(response.text, 'html.parser')

    parrafo_fecha = soup.find("p", class_="lead").getText()
    if not parrafo_fecha:
        print("Error: No se encontró el párrafo de la fecha en el HTML.")
        return None, None, None, None
    regex_fecha = r"\d{2}/\d{2}/\d{4}"
    fecha = re.search(regex_fecha, parrafo_fecha).group()
    fecha_iso = datetime.strptime(fecha, "%d/%m/%Y").strftime("%Y-%m-%d")

    regex_nro_sorteo = r"Nro\. Sorteo:\s*(\d+)"
    nro_sorteo = re.search(regex_nro_sorteo, parrafo_fecha).group(1)

    tabla = soup.find("table", class_="table text-center")
    if not tabla:
        print("Error: No se encontró la tabla de resultados.")
        return None, None, None, None
    titulos = tabla.find_all("span", class_="sorteo")
    numeros = tabla.find_all("td", class_="nro")

    for i in range(len(titulos)):
        titulo = titulos[i].getText().capitalize()
        numeros_sorteados = numeros[i].getText().split(" - ")
        if titulo != "Siempre sale":
            pozo_extra += numeros_sorteados
        if i == (len(titulos) - 1):
            pozo_extra = [x for x in pozo_extra]
        resultados.append({
            "titulo":titulo,
            "numeros": numeros_sorteados
        })

    pozo_extra = list(set(pozo_extra))
    pozo_extra.sort(key=int)

    resultados.append({
        "titulo": "Pozo extra",
        "numeros": pozo_extra
    })

    return resultados, fecha_iso, nro_sorteo, categorias

def mas_sorteados(supabase):
    query = """
        SELECT numero, COUNT(*) as cantidad
        FROM resultados_modalidad
        GROUP BY numero
        ORDER BY cantidad DESC
        LIMIT 6;
        """
    data = supabase.table("resultados_modalidad").select("numero, COUNT(*) as cantidad").group("numero").order("cantidad", desc=True).limit(6).execute()
    if data.error:
        print(f"Error executing SQL query: {data.error}")
        return []
    return data.data
