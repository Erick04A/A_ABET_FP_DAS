from abc import ABC, abstractmethod
from typing import List, Tuple
from .models import Species

class CompatibilityStrategy(ABC):
    @abstractmethod
    def check_compatibility(self, new_species: Species, existing_fish: List[Species]) -> Tuple[bool, List[str]]:
        """
        Retorna una tupla (es_compatible, motivos_incompatibilidad)
        """
        pass

class WaterParameterStrategy(CompatibilityStrategy):
    def check_compatibility(self, new_species: Species, existing_fish: List[Species]) -> Tuple[bool, List[str]]:
        reasons = []
        compatible = True
        
        for fish in existing_fish:
            # Verificar solapamiento de pH
            # Rango 1: [new_species.min_ph, new_species.max_ph]
            # Rango 2: [fish.min_ph, fish.max_ph]
            overlap_min_ph = max(new_species.min_ph, fish.min_ph)
            overlap_max_ph = min(new_species.max_ph, fish.max_ph)
            
            if overlap_min_ph > overlap_max_ph:
                compatible = False
                reasons.append(
                    f"Incompatibilidad de pH con {fish.common_name}. "
                    f"Rango requerido por {new_species.common_name}: {new_species.min_ph}-{new_species.max_ph}, "
                    f"rango de {fish.common_name}: {fish.min_ph}-{fish.max_ph}."
                )

            # Verificar solapamiento de Temperatura
            overlap_min_temp = max(new_species.min_temp_c, fish.min_temp_c)
            overlap_max_temp = min(new_species.max_temp_c, fish.max_temp_c)
            
            if overlap_min_temp > overlap_max_temp:
                compatible = False
                reasons.append(
                    f"Incompatibilidad de Temperatura con {fish.common_name}. "
                    f"Rango requerido por {new_species.common_name}: {new_species.min_temp_c}-{new_species.max_temp_c}°C, "
                    f"rango de {fish.common_name}: {fish.min_temp_c}-{fish.max_temp_c}°C."
                )
                
        return compatible, reasons

class AggressionStrategy(CompatibilityStrategy):
    def check_compatibility(self, new_species: Species, existing_fish: List[Species]) -> Tuple[bool, List[str]]:
        reasons = []
        compatible = True
        
        # Regla 1: Un pez agresivo (ej. Betta) no puede cohabitar con ningún otro pez en el mismo espacio.
        if new_species.aggression_level == "aggressive" and len(existing_fish) > 0:
            compatible = False
            reasons.append(
                f"La especie {new_species.common_name} es calificada como 'agresiva' "
                f"y no puede ser agregada a un acuario que ya contiene otras especies."
            )
            
        # Regla 2: Si ya hay un pez agresivo en el acuario, no se pueden agregar más peces.
        for fish in existing_fish:
            if fish.aggression_level == "aggressive":
                compatible = False
                reasons.append(
                    f"El acuario ya contiene una especie agresiva ({fish.common_name}) "
                    f"que atacará a {new_species.common_name}."
                )
                
            # Regla 3: Peces semi-agresivos (ej. Escalares) y presas pequeñas o invertebrados (ej. Gambas)
            if (new_species.aggression_level == "semi-aggressive" and fish.common_name == "Gamba Cereza") or \
               (fish.aggression_level == "semi-aggressive" and new_species.common_name == "Gamba Cereza"):
                compatible = False
                reasons.append(
                    "Peces semi-agresivos e invertebrados pequeños (como la Gamba Cereza) no son compatibles "
                    "ya que serán cazados por el pez de mayor tamaño."
                )
                
        return compatible, reasons

class CompatibilityValidator:
    def __init__(self):
        self.strategies: List[CompatibilityStrategy] = [
            WaterParameterStrategy(),
            AggressionStrategy()
        ]
        
    def validate(self, new_species: Species, existing_fish: List[Species]) -> Tuple[bool, List[str]]:
        all_reasons = []
        overall_compatible = True
        
        for strategy in self.strategies:
            comp, reasons = strategy.check_compatibility(new_species, existing_fish)
            if not comp:
                overall_compatible = False
                all_reasons.extend(reasons)
                
        return overall_compatible, all_reasons
