from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse
from pydantic import BaseModel

# Importamos nuestros módulos locales
from .scraper import obtener_ultimo_sorteo, comparar_jugada, ultimo_sorteo, mas_sorteados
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
    try:
        if not supabase:
            return JSONResponse(content={"error": "Credenciales de Supabase faltantes"}, status_code=500)

        resultados, fecha, nro_sorteo, categorias = ultimo_sorteo()
        
        if resultados is None:
            return JSONResponse(content={"error": "Fallo al obtener la página de resultados (Posible bloqueo 403)"}, status_code=500)

        res_sorteo = supabase.table("sorteos").upsert({
            "nro_sorteo": nro_sorteo,
            "fecha": fecha
        }).execute()
        
        for resultado in resultados:
            supabase.table("resultados_modalidad").upsert({
                "nro_sorteo": nro_sorteo,
                "id_modalidad": categorias[resultado["titulo"]],
                "numeros": resultado["numeros"]
            }).execute()
            
        return JSONResponse(content={
            "message": "Base de datos actualizada con éxito", 
            "sorteo": nro_sorteo,
            "fecha": fecha
        }, status_code=200)

    except Exception as e:
        return JSONResponse(content={"error": f"Error interno del servidor: {str(e)}"}, status_code=500)
    
@app.get("/api/stats")
def endpoint_stats():
    try:
        if not supabase:
            return JSONResponse(content={"error": "Credenciales de Supabase faltantes"}, status_code=500)
        
        data = mas_sorteados(supabase)
        return JSONResponse(content=data, status_code=200)
    except Exception as e:
        return JSONResponse(content={"error": f"Error interno del servidor: {str(e)}"}, status_code=500)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)