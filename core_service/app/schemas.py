from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

# Schemas de Usuario
class UserBase(BaseModel):
    username: str
    email: str

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# Schemas de Especie
class SpeciesBase(BaseModel):
    common_name: str
    scientific_name: str
    min_ph: float
    max_ph: float
    min_temp_c: float
    max_temp_c: float
    aggression_level: str

class SpeciesResponse(SpeciesBase):
    id: int

    class Config:
        from_attributes = True

# Schemas de Peces
class FishBase(BaseModel):
    aquarium_id: int
    species_id: int
    nickname: Optional[str] = None

class FishCreate(FishBase):
    pass

class FishResponse(BaseModel):
    id: int
    aquarium_id: int
    nickname: Optional[str]
    species: SpeciesResponse

    class Config:
        from_attributes = True

# Schemas de Peceras (Aquariums)
class AquariumBase(BaseModel):
    name: str
    volume_liters: float
    target_ph: float
    target_temp_c: float
    target_ammonia: float

class AquariumCreate(AquariumBase):
    user_id: int

class AquariumResponse(AquariumBase):
    id: int
    user_id: int
    created_at: datetime
    fish_list: List[FishResponse] = []

    class Config:
        from_attributes = True

# Schema de Compatibilidad
class CompatibilityCheckRequest(BaseModel):
    aquarium_id: int
    species_id: int

class CompatibilityCheckResponse(BaseModel):
    compatible: bool
    reasons: List[str]
