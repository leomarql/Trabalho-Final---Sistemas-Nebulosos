"""Camada de explicação: textos offline e verificação dos números citados."""
from .offline import explicar_mamdani, explicar_pertinencia, explicar_sugeno
from .verificacao import numeros_sem_respaldo

__all__ = ["explicar_mamdani", "explicar_sugeno", "explicar_pertinencia", "numeros_sem_respaldo"]
