"""Sistemas de inferência nebulosa Mamdani e Sugeno (Takagi-Sugeno-Kang).

Cada chamada a `inferir` devolve não só a saída, mas o rastro completo do
cálculo (fuzzificação, grau de cada regra, conjuntos implicados, agregação e
defuzzificação). É esse rastro que a interface mostra passo a passo e que a
camada de explicação (offline ou LLM) recebe: o texto só pode citar números que
o programa calculou.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import defuzzificacao as dfz
from .operadores import S_NORMAS, T_NORMAS, s_norma, t_norma
from .variaveis import AtivacaoRegra, Regra, VariavelLinguistica, grau_antecedente

IMPLICACOES = {"min": "Mínimo (Mamdani)", "produto": "Produto (Larsen)"}
AGREGACOES = {k: v[0] for k, v in S_NORMAS.items() if k != "soma_drastica"}


def _r(v, casas=4):
    return round(float(v), casas)


class _SistemaBase:
    tipo = ""

    def __init__(self, nome: str, entradas: list[VariavelLinguistica], regras: list[Regra],
                 e: str = "min", ou: str = "max", descricao: str = ""):
        self.nome = nome
        self.descricao = descricao
        self.entradas = list(entradas)
        self.regras = list(regras)
        self.e, self.ou = e, ou
        t_norma(e), s_norma(ou)  # valida
        self._valida_antecedentes()

    # --------------------------------------------------------------
    def entrada(self, nome: str) -> VariavelLinguistica:
        for v in self.entradas:
            if v.nome == nome:
                return v
        raise KeyError(f"entrada desconhecida: {nome!r}")

    def _valida_antecedentes(self):
        if not self.regras:
            raise ValueError("o sistema precisa de pelo menos uma regra")
        nomes = [v.nome for v in self.entradas]
        if len(set(nomes)) != len(nomes):
            raise ValueError(f"entradas repetidas: {nomes}")
        for i, r in enumerate(self.regras, 1):
            for a in r.antecedentes:
                if a.variavel not in nomes:
                    raise ValueError(f"regra {i}: entrada desconhecida {a.variavel!r}")
                self.entrada(a.variavel).termo(a.termo)

    def _fuzzifica(self, valores: dict[str, float]):
        avisos = []
        fuzz = {}
        for v in self.entradas:
            if v.nome not in valores:
                raise ValueError(f"falta o valor da entrada {v.nome!r}")
            x = float(valores[v.nome])
            if not v.minimo <= x <= v.maximo:
                avisos.append(f"{v.nome} = {x:g} está fora do universo [{v.minimo:g}, {v.maximo:g}]")
            fuzz[v.nome] = v.fuzzificar(x)
        return fuzz, avisos

    def _ativacoes(self, fuzz, extra_fn=None) -> list[AtivacaoRegra]:
        t, s = t_norma(self.e), s_norma(self.ou)
        ativ = []
        for i, r in enumerate(self.regras, 1):
            graus, g = grau_antecedente(r, fuzz, t, s)
            if len(r.antecedentes) == 1:
                op = "nenhum (um só antecedente)"
            elif r.conector == "e":
                op = f"E = {T_NORMAS[self.e][0].lower()}"
            else:
                op = f"OU = {S_NORMAS[self.ou][0].lower()}"
            ativ.append(AtivacaoRegra(
                indice=i, texto=self._texto_regra(r), operador=op,
                graus_antecedentes=[{"variavel": a.variavel, "termo": a.termo,
                                     "negado": a.negado, "grau": gr}
                                    for a, gr in zip(r.antecedentes, graus)],
                grau_antecedente=g, peso=r.peso, grau_disparo=g * r.peso))
        return ativ

    def _texto_regra(self, r: Regra) -> str:
        raise NotImplementedError

    def inferir(self, valores):
        raise NotImplementedError

    def superficie(self, var_x: str, var_y: str | None = None, n: int = 25, fixos=None):
        """Curva (1 entrada) ou superfície (2 entradas) de controle."""
        fixos = dict(fixos or {})
        vx = self.entrada(var_x)
        xs = np.linspace(vx.minimo, vx.maximo, n)
        base = {v.nome: fixos.get(v.nome, (v.minimo + v.maximo) / 2) for v in self.entradas}
        if var_y is None:
            return xs, np.array([self.inferir({**base, var_x: x}).saida for x in xs])
        vy = self.entrada(var_y)
        ys = np.linspace(vy.minimo, vy.maximo, n)
        z = np.array([[self.inferir({**base, var_x: x, var_y: yy}).saida for x in xs] for yy in ys])
        return xs, ys, z


# ======================================================================
# Mamdani
# ======================================================================
@dataclass
class ResultadoMamdani:
    sistema: str
    entradas: dict[str, float]
    fuzzificacao: dict[str, dict[str, float]]
    ativacoes: list[AtivacaoRegra]
    universo: np.ndarray
    implicados: np.ndarray  # (n_regras, n_pontos)
    agregado: np.ndarray
    saida: float
    variavel_saida: str
    metodo: str
    configuracao: dict
    todas_defuzz: dict[str, float] = field(default_factory=dict)
    avisos: list[str] = field(default_factory=list)

    def para_dict(self, casas: int = 4) -> dict:
        """Resumo serializável (sem os vetores), usado nas explicações."""
        return {
            "tipo": "Mamdani",
            "sistema": self.sistema,
            "configuracao": self.configuracao,
            "entradas": {k: _r(v, casas) for k, v in self.entradas.items()},
            "fuzzificacao": {v: {t: _r(g, casas) for t, g in d.items()}
                             for v, d in self.fuzzificacao.items()},
            "regras": [a.para_dict(casas) for a in self.ativacoes],
            "altura_agregado": _r(self.agregado.max() if self.agregado.size else 0, casas),
            "defuzzificacao": {"metodo": self.metodo, "saida": _r(self.saida, casas),
                               "variavel": self.variavel_saida},
            "outros_metodos": {k: _r(v, casas) for k, v in self.todas_defuzz.items()},
            "avisos": self.avisos,
        }


class SistemaMamdani(_SistemaBase):
    tipo = "Mamdani"

    def __init__(self, nome, entradas, saida: VariavelLinguistica, regras,
                 e="min", ou="max", implicacao="min", agregacao="max",
                 defuzzificacao="centroide", n_pontos=1001, descricao=""):
        self.saida = saida
        super().__init__(nome, entradas, regras, e, ou, descricao)
        if implicacao not in IMPLICACOES:
            raise ValueError(f"implicação desconhecida: {implicacao!r}")
        if agregacao not in AGREGACOES:
            raise ValueError(f"agregação desconhecida: {agregacao!r}")
        if defuzzificacao not in dfz.METODOS:
            raise ValueError(f"defuzzificação desconhecida: {defuzzificacao!r}")
        self.implicacao, self.agregacao = implicacao, agregacao
        self.defuzzificacao, self.n_pontos = defuzzificacao, int(n_pontos)
        for i, r in enumerate(self.regras, 1):
            if not isinstance(r.consequente, str):
                raise ValueError(f"regra {i}: no Mamdani o consequente é um termo da saída")
            self.saida.termo(r.consequente)

    def _texto_regra(self, r):
        return r.texto(self.saida.nome)

    def configuracao(self) -> dict:
        return {"E": self.e, "OU": self.ou, "implicacao": self.implicacao,
                "agregacao": self.agregacao, "defuzzificacao": self.defuzzificacao,
                "pontos_universo_saida": self.n_pontos}

    def inferir(self, valores: dict[str, float]) -> ResultadoMamdani:
        fuzz, avisos = self._fuzzifica(valores)
        ativ = self._ativacoes(fuzz)
        y = self.saida.universo(self.n_pontos)
        impl = np.zeros((len(self.regras), y.size))
        for k, (r, a) in enumerate(zip(self.regras, ativ)):
            mu_b = self.saida.termo(r.consequente).mf(y)
            impl[k] = (np.minimum(a.grau_disparo, mu_b) if self.implicacao == "min"
                       else a.grau_disparo * mu_b)
        agg_op = s_norma(self.agregacao)
        agreg = impl[0].copy()
        for linha in impl[1:]:
            agreg = agg_op(agreg, linha)
        agreg = np.clip(agreg, 0.0, 1.0)

        todas = {}
        if np.sum(agreg) <= 0:
            # mesmo comportamento do MATLAB: sem regra ativa, saída = meio do universo
            saida = (self.saida.minimo + self.saida.maximo) / 2
            avisos.append("nenhuma regra foi ativada; a saída foi fixada no meio do universo")
        else:
            todas = {m: dfz.defuzzificar(y, agreg, m) for m in dfz.METODOS}
            saida = todas[self.defuzzificacao]
        return ResultadoMamdani(self.nome, {k: float(v) for k, v in valores.items()},
                                fuzz, ativ, y, impl, agreg, float(saida), self.saida.nome,
                                self.defuzzificacao, self.configuracao(), todas, avisos)

    def __call__(self, **valores) -> float:
        return self.inferir(valores).saida

# ======================================================================
# Sugeno
# ======================================================================
@dataclass
class ResultadoSugeno:
    sistema: str
    entradas: dict[str, float]
    fuzzificacao: dict[str, dict[str, float]]
    ativacoes: list[AtivacaoRegra]  # extra: z (saída da regra) e w_norm
    saida: float
    variavel_saida: str
    configuracao: dict
    avisos: list[str] = field(default_factory=list)

    def para_dict(self, casas: int = 4) -> dict:
        return {
            "tipo": "Sugeno",
            "sistema": self.sistema,
            "configuracao": self.configuracao,
            "entradas": {k: _r(v, casas) for k, v in self.entradas.items()},
            "fuzzificacao": {v: {t: _r(g, casas) for t, g in d.items()}
                             for v, d in self.fuzzificacao.items()},
            "regras": [a.para_dict(casas) for a in self.ativacoes],
            "soma_pesos": _r(sum(a.grau_disparo for a in self.ativacoes), casas),
            "saida": None if np.isnan(self.saida) else _r(self.saida, casas),
            "variavel_saida": self.variavel_saida,
            "avisos": self.avisos,
        }


class SistemaSugeno(_SistemaBase):
    tipo = "Sugeno"

    def __init__(self, nome, entradas, regras, nome_saida="saída", e="produto", ou="max",
                 metodo="media_ponderada", descricao=""):
        super().__init__(nome, entradas, regras, e, ou, descricao)
        if metodo not in ("media_ponderada", "soma_ponderada"):
            raise ValueError("metodo deve ser 'media_ponderada' ou 'soma_ponderada'")
        self.metodo = metodo
        self.nome_saida = nome_saida
        nomes = {v.nome for v in self.entradas}
        for i, r in enumerate(self.regras, 1):
            if not isinstance(r.consequente, dict):
                raise ValueError(f"regra {i}: no Sugeno o consequente é {{'const': r, entrada: p}}")
            desconhecidas = set(r.consequente) - nomes - {"const"}
            if desconhecidas:
                raise ValueError(f"regra {i}: coeficientes para entradas desconhecidas {desconhecidas}")

    @property
    def ordem(self) -> int:
        return 1 if any(v != 0 for r in self.regras for k, v in r.consequente.items()
                        if k != "const") else 0

    def _texto_regra(self, r):
        return r.texto(self.nome_saida)

    def configuracao(self) -> dict:
        return {"E": self.e, "OU": self.ou, "ordem": self.ordem, "metodo": self.metodo}

    def inferir(self, valores: dict[str, float]) -> ResultadoSugeno:
        fuzz, avisos = self._fuzzifica(valores)
        ativ = self._ativacoes(fuzz)
        zs = []
        for r, a in zip(self.regras, ativ):
            z = r.consequente.get("const", 0.0) + sum(
                p * float(valores[k]) for k, p in r.consequente.items() if k != "const")
            zs.append(float(z))
        w = np.array([a.grau_disparo for a in ativ])
        soma = float(w.sum())
        for a, z, wi in zip(ativ, zs, w):
            a.extra["z"] = z
            a.extra["w_normalizado"] = float(wi / soma) if soma > 0 else 0.0
        if self.metodo == "soma_ponderada":
            saida = float(np.dot(w, zs))
        elif soma > 0:
            saida = float(np.dot(w, zs) / soma)
        else:
            saida = float("nan")
            avisos.append("nenhuma regra foi ativada; a média ponderada é indefinida")
        return ResultadoSugeno(self.nome, {k: float(v) for k, v in valores.items()},
                               fuzz, ativ, saida, self.nome_saida, self.configuracao(), avisos)

    def __call__(self, **valores) -> float:
        return self.inferir(valores).saida

