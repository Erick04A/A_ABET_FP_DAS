from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    aquariums = relationship("Aquarium", back_populates="owner")

class Aquarium(Base):
    __tablename__ = "aquariums"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    volume_liters = Column(Float, nullable=False)
    target_ph = Column(Float, default=7.0)
    target_temp_c = Column(Float, default=24.0)
    target_ammonia = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="aquariums")
    fish_list = relationship("Fish", back_populates="aquarium", cascade="all, delete-orphan")

class Species(Base):
    __tablename__ = "species"

    id = Column(Integer, primary_key=True, index=True)
    common_name = Column(String, nullable=False)
    scientific_name = Column(String, nullable=False)
    min_ph = Column(Float, nullable=False)
    max_ph = Column(Float, nullable=False)
    min_temp_c = Column(Float, nullable=False)
    max_temp_c = Column(Float, nullable=False)
    aggression_level = Column(String, nullable=False) # peaceful, semi-aggressive, aggressive
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    fish_instances = relationship("Fish", back_populates="species")

class Fish(Base):
    __tablename__ = "fish"

    id = Column(Integer, primary_key=True, index=True)
    aquarium_id = Column(Integer, ForeignKey("aquariums.id", ondelete="CASCADE"))
    species_id = Column(Integer, ForeignKey("species.id", ondelete="RESTRICT"))
    nickname = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    aquarium = relationship("Aquarium", back_populates="fish_list")
    species = relationship("Species", back_populates="fish_instances")
