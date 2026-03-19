from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse
from pydantic import BaseModel

# Importamos nuestros módulos locales
from .scraper import obtener_ultimo_sorteo, comparar_jugada, ultimo_sorteo
from .database import supabase


app = FastAPI()

# Configuración CORS indispensable para que el frontend pueda hablarle
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # En producción, cambia "*" por "https://tu-frontend.vercel.app"
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

class JugadaRequest(BaseModel):
    jugada: list[str]

@app.get("/api/sorteos")
def endpoint_sorteos():
    data = obtener_ultimo_sorteo()
    return JSONResponse(content=data, status_code=200)

@app.post("/api/comparar")
def endpoint_comparar(jugada: JugadaRequest):
    resultados = comparar_jugada(jugada.jugada)
    return JSONResponse(content=resultados, status_code=200)

@app.get("/api/cron")
def endpoint_actualizar_db():
    resultados, fecha, nro_sorteo, categorias = ultimo_sorteo()
    try:
        supabase.table("sorteos").upsert({
            "nro_sorteo": nro_sorteo,
            "fecha": fecha
        }).execute()

    except Exception as e:
        print(f"Error al insertar sorteo {nro_sorteo} día {fecha}: {e}")
    
    for resultado in resultados:
        try:
            supabase.table("resultados_modalidad").upsert({
                "nro_sorteo": nro_sorteo,
                "id_modalidad": categorias[resultado["titulo"]],
                "numeros": resultado["numeros"]
            }).execute()
        except Exception as e:
            print(f"Error al insertar resultado sorteo {nro_sorteo} modalidad {resultado['titulo']}: {e}")
    return JSONResponse(content={"message": "Base de datos actualizada"}, status_code=200)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)