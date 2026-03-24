from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse
from pydantic import BaseModel

from .scraper import obtener_ultimo_sorteo, comparar_jugada, ultimo_sorteo
from .database import supabase


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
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
    
@app.get("/api/estadisticas/frecuentes")
def obtener_numeros_frecuentes(
    modalidad_id: int = None, 
    columna: str = "apariciones", 
    sentido: str = "desc"
):
    try:
        response = supabase.rpc(
            'numeros_mas_frecuentes', 
            {
                'filtro_modalidad': modalidad_id,
                'orden_columna': columna,
                'orden_sentido': sentido
            }
        ).execute()
        
        return JSONResponse(content=response.data, status_code=200)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)
    
@app.post("/api/estadisticas/historico")
def verificar_historico(jugada: JugadaRequest):
    try:
        jugada_int = [int(n) for n in jugada.jugada]
        
        response = supabase.rpc(
            'verificar_jugada_historica', 
            {'mi_jugada': jugada_int}
        ).execute()
        
        return JSONResponse(content={
            "total_premios_historicos": len(response.data),
            "detalle": response.data
        }, status_code=200)
        
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)