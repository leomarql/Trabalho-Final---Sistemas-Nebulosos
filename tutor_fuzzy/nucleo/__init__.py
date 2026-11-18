"""Núcleo de cálculo do Tutor Fuzzy (sem dependência de interface ou de LLM)."""
from .pertinencia import TIPOS, FuncaoPertinencia, gaussmf, gbellmf, sigmf, singleton, trapmf, trimf
from .sistemas import ResultadoMamdani, ResultadoSugeno, SistemaMamdani, SistemaSugeno
from .variaveis import Antecedente, Regra, Termo, VariavelLinguistica

__all__ = [
    "TIPOS", "FuncaoPertinencia", "trimf", "trapmf", "gaussmf", "gbellmf", "sigmf", "singleton",
    "SistemaMamdani", "SistemaSugeno", "ResultadoMamdani", "ResultadoSugeno",
    "Antecedente", "Regra", "Termo", "VariavelLinguistica",
]
