# backend/main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
from datetime import datetime

app = FastAPI(title="IA Climática API")

# Permitir requests desde Flutter app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================
# MODELOS DE DATOS
# ==========================================
class Prediccion(BaseModel):
    lat: float
    lon: float

class Feedback(BaseModel):
    prediccion_id: int
    llovio: bool
    cuando: str = None

# ==========================================
# FUNCIÓN: Obtener clima de Open-Meteo
# ==========================================
def obtener_clima(lat: float, lon: float):
    """Consulta Open-Meteo API"""
    url = f"https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,precipitation,wind_speed_10m,relative_humidity_2m,pressure_msl",
        "hourly": "precipitation_probability",
        "forecast_days": 1
    }
    
    response = requests.get(url, params=params)
    
    if response.status_code != 200:
        raise HTTPException(status_code=500, detail="Error al obtener datos climáticos")
    
    return response.json()

# ==========================================
# LÓGICA DE PREDICCIÓN v1 (SIMPLE)
# ==========================================
def predecir_lluvia_v1(datos_clima):
    """
    Versión 1: Reglas hardcodeadas
    Esto lo vamos a reemplazar por ML después
    """
    current = datos_clima['current']
    hourly = datos_clima['hourly']
    
    temp = current['temperature_2m']
    precipitacion_actual = current['precipitation']
    viento = current['wind_speed_10m']
    humedad = current['relative_humidity_2m']
    
    # Probabilidad de lluvia en próxima hora
    prob_lluvia = hourly['precipitation_probability'][0] / 100.0
    
    # REGLAS SIMPLES (v1)
    lloverá = False
    en_minutos = 999
    confianza = 0.5
    razon = ""
    
    # Regla 1: Ya está lloviendo
    if precipitacion_actual > 0.1:
        lloverá = True
        en_minutos = 0
        confianza = 0.95
        razon = "Ya está precipitando"
    
    # Regla 2: Alta probabilidad + alta humedad
    elif prob_lluvia > 0.7 and humedad > 80:
        lloverá = True
        en_minutos = 30
        confianza = 0.8
        razon = f"Alta probabilidad ({prob_lluvia*100:.0f}%) y humedad ({humedad}%)"
    
    # Regla 3: Probabilidad media + condiciones favorables
    elif prob_lluvia > 0.5 and humedad > 70 and viento < 20:
        lloverá = True
        en_minutos = 60
        confianza = 0.6
        razon = f"Condiciones favorables para lluvia"
    
    else:
        lloverá = False
        razon = f"Probabilidad baja ({prob_lluvia*100:.0f}%)"
        confianza = 0.7
    
    return {
        "lloverá": lloverá,
        "en_minutos": en_minutos,
        "confianza": confianza,
        "razon": razon,
        "datos_usados": {
            "temperatura": temp,
            "viento": viento,
            "humedad": humedad,
            "prob_lluvia_gfs": prob_lluvia
        }
    }

# ==========================================
# ENDPOINTS API
# ==========================================

@app.get("/")
def root():
    return {
        "app": "IA Climática API",
        "version": "0.1",
        "status": "online"
    }

@app.post("/predecir")
def predecir(prediccion: Prediccion):
    """
    Endpoint principal: Predice si lloverá
    """
    try:
        # 1. Obtener datos climáticos
        datos_clima = obtener_clima(prediccion.lat, prediccion.lon)
        
        # 2. Hacer predicción
        resultado = predecir_lluvia_v1(datos_clima)
        
        # 3. Retornar predicción
        return {
            "timestamp": datetime.now().isoformat(),
            "ubicacion": {
                "lat": prediccion.lat,
                "lon": prediccion.lon
            },
            "prediccion": resultado,
            "id": 1
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/feedback")
def recibir_feedback(feedback: Feedback):
    """
    Endpoint para retroalimentación del usuario
    """
    print(f"📝 Feedback recibido: Predicción #{feedback.prediccion_id} - Llovió: {feedback.llovio}")
    
    return {
        "mensaje": "Gracias por tu feedback! El modelo aprenderá de esto.",
        "prediccion_id": feedback.prediccion_id
    }

@app.get("/salud")
def salud():
    """Health check"""
    return {"status": "healthy"}