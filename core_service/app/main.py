import os
import json
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import redis

from .database import get_db, Base, engine
from . import models, schemas
from .compatibility import CompatibilityValidator

import time
from sqlalchemy.exc import OperationalError

# Inicializar Base de Datos con reintentos para soportar el arranque lento de PostgreSQL en Docker
db_connected = False
retries = 15
while not db_connected and retries > 0:
    try:
        Base.metadata.create_all(bind=engine)
        db_connected = True
        print("Base de datos PostgreSQL conectada y tablas verificadas/creadas.")
    except OperationalError as e:
        retries -= 1
        print(f"Esperando a PostgreSQL... Reintentos restantes: {retries}. Error: {e}")
        time.sleep(3)

if not db_connected:
    raise Exception("No se pudo conectar a PostgreSQL tras varios intentos.")

app = FastAPI(title="AquaSmart Core Service", version="1.0")

# Inicializar Cliente de Redis
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
try:
    redis_client = redis.from_url(REDIS_URL, decode_responses=True)
    print("Redis conectado exitosamente.")
except Exception as e:
    redis_client = None
    print(f"Error conectando a Redis: {e}")

validator = CompatibilityValidator()

@app.get("/health", status_code=status.HTTP_200_OK)
def health_check():
    return {"status": "healthy", "service": "core_service"}

# --- ENDPOINTS DE USUARIOS ---
@app.post("/users", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="El nombre de usuario ya está registrado.")
    
    hashed_pwd = user.password # Simulación de hash (en producción usar bcrypt)
    new_user = models.User(username=user.username, email=user.email, password_hash=hashed_pwd)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.get("/users/{user_id}", response_model=schemas.UserResponse)
def read_user(user_id: int, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    return db_user

# --- ENDPOINTS DE PECERAS (AQUARIUMS) ---
@app.post("/aquariums", response_model=schemas.AquariumResponse, status_code=status.HTTP_201_CREATED)
def create_aquarium(aquarium: schemas.AquariumCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.id == aquarium.user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado para asociar pecera.")
    
    new_aq = models.Aquarium(**aquarium.model_dump())
    db.add(new_aq)
    db.commit()
    db.refresh(new_aq)
    return new_aq

@app.get("/aquariums/{aquarium_id}", response_model=schemas.AquariumResponse)
def read_aquarium(aquarium_id: int, db: Session = Depends(get_db)):
    db_aq = db.query(models.Aquarium).filter(models.Aquarium.id == aquarium_id).first()
    if not db_aq:
        raise HTTPException(status_code=404, detail="Pecera no encontrada.")
    return db_aq

# --- ENDPOINTS DEL CATÁLOGO DE ESPECIES ---
@app.get("/species", response_model=List[schemas.SpeciesResponse])
def get_species_catalog(db: Session = Depends(get_db)):
    cache_key = "species_catalog"
    
    # 1. Intentar obtener del caché de Redis
    if redis_client:
        try:
            cached_data = redis_client.get(cache_key)
            if cached_data:
                print("Caché HIT para catálogo de especies.")
                return json.loads(cached_data)
        except Exception as e:
            print(f"Error leyendo de Redis: {e}")
            
    # 2. Si no está en caché, leer de la base de datos
    print("Caché MISS para catálogo de especies. Leyendo de PostgreSQL...")
    species_list = db.query(models.Species).all()
    
    # 3. Guardar en el caché de Redis por 60 segundos
    if redis_client:
        try:
            # Serializar la lista de objetos SQLAlchemy a JSON usando los esquemas Pydantic
            serialized_data = json.dumps([schemas.SpeciesResponse.model_validate(s).model_dump() for s in species_list])
            redis_client.setex(cache_key, 60, serialized_data)
            print("Guardado en caché de Redis.")
        except Exception as e:
            print(f"Error escribiendo en Redis: {e}")
            
    return species_list

# --- ENDPOINT DE CONSULTA DE COMPATIBILIDAD ---
@app.post("/compatibility/check", response_model=schemas.CompatibilityCheckResponse)
def check_fish_compatibility(req: schemas.CompatibilityCheckRequest, db: Session = Depends(get_db)):
    cache_key = f"compatibility_{req.aquarium_id}_{req.species_id}"
    
    # 1. Intentar leer de Redis
    if redis_client:
        try:
            cached_res = redis_client.get(cache_key)
            if cached_res:
                print(f"Caché HIT para compatibilidad: {cache_key}")
                return json.loads(cached_res)
        except Exception as e:
            print(f"Error leyendo de Redis: {e}")
            
    # 2. Si es MISS, realizar el cálculo
    print(f"Caché MISS para compatibilidad: {cache_key}. Calculando...")
    
    # Obtener la especie a agregar
    new_species = db.query(models.Species).filter(models.Species.id == req.species_id).first()
    if not new_species:
        raise HTTPException(status_code=404, detail="Especie no encontrada.")
        
    # Obtener los peces existentes en la pecera
    db_aq = db.query(models.Aquarium).filter(models.Aquarium.id == req.aquarium_id).first()
    if not db_aq:
        raise HTTPException(status_code=404, detail="Pecera no encontrada.")
        
    existing_species = [f.species for f in db_aq.fish_list]
    
    # Ejecutar validaciones del Patrón Strategy
    compatible, reasons = validator.validate(new_species, existing_species)
    
    res_payload = {
        "compatible": compatible,
        "reasons": reasons
    }
    
    # 3. Guardar resultado en Redis por 120 segundos
    if redis_client:
        try:
            redis_client.setex(cache_key, 120, json.dumps(res_payload))
            print("Resultado de compatibilidad guardado en Redis.")
        except Exception as e:
            print(f"Error escribiendo en Redis: {e}")
            
    return res_payload

# --- ENDPOINT PARA AGREGAR PEZ ---
@app.post("/fish", response_model=schemas.FishResponse, status_code=status.HTTP_201_CREATED)
def add_fish(fish: schemas.FishCreate, db: Session = Depends(get_db)):
    # 1. Validar que la pecera y la especie existan
    db_aq = db.query(models.Aquarium).filter(models.Aquarium.id == fish.aquarium_id).first()
    if not db_aq:
        raise HTTPException(status_code=404, detail="Pecera no encontrada.")
        
    db_species = db.query(models.Species).filter(models.Species.id == fish.species_id).first()
    if not db_species:
        raise HTTPException(status_code=404, detail="Especie no encontrada.")
        
    # 2. Ejecutar validación de compatibilidad biológica antes de agregar
    existing_species = [f.species for f in db_aq.fish_list]
    compatible, reasons = validator.validate(db_species, existing_species)
    
    if not compatible:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Incompatibilidad detectada: {', '.join(reasons)}"
        )
        
    # 3. Agregar el pez
    new_fish = models.Fish(aquarium_id=fish.aquarium_id, species_id=fish.species_id, nickname=fish.nickname)
    db.add(new_fish)
    db.commit()
    db.refresh(new_fish)
    
    # Invalidar caché de compatibilidad para esta pecera
    if redis_client:
        try:
            keys = redis_client.keys(f"compatibility_{fish.aquarium_id}_*")
            if keys:
                redis_client.delete(*keys)
                print(f"Caché invalidado para pecera {fish.aquarium_id}")
        except Exception as e:
            print(f"Error invalidando caché: {e}")
            
    return new_fish
