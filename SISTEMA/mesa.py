"""Mesa 2.1. Aritmética opcional, sem sorteio e sem escrita nas fichas.

Quem narra estabelece ação, custo, defesa e modificadores antes dos dados.
Ex.: ataque((18, 5), 16, '1d8 + 2', [7], pv=14, protecao=0)
Para defesa ativa, substitua a CD por (face, bônus total).
"""
from dataclasses import dataclass
import re


def _natural(n):
    if type(n) is not int or n < 0:
        raise ValueError("Esperado um inteiro não negativo")
    return n


def pagar(saldo, custo):
    """Custos voluntários. None representa uma reserva inexistente."""
    _natural(custo)
    if saldo is None and custo == 0:
        return None
    if saldo is None or _natural(saldo) < custo:
        raise ValueError("Sem reserva para esta opção")
    return saldo - custo


def reacao(pe, usadas, custo=0):
    if _natural(usadas) >= 2:
        raise ValueError("Restou a defesa passiva")
    return pagar(pe, _natural(custo) + 2 * usadas)


def proxima(troca, intervalo):
    return _natural(troca) + _natural(intervalo) + 1


def base(perfil, faces):
    """Valida cada face, sem interpretar a expressão como código."""
    m = re.fullmatch(r"([1-9][0-9]*)d(4|6|8|10|12)(?:\s*\+\s*(\d+))?", perfil.strip())
    if not m or int(m[1]) != len(faces):
        raise ValueError("Expressão de dano ou quantidade de dados inválida")
    if any(type(f) is not int or not 1 <= f <= int(m[2]) for f in faces):
        raise ValueError("Face de dano fora do dado")
    return sum(faces) + int(m[3] or 0)


def _d20(rolagem):
    face, bonus = rolagem
    if type(face) is not int or not 1 <= face <= 20 or type(bonus) is not int:
        raise ValueError("Informe face do d20 e bônus total inteiro")
    return (int(face == 20) - int(face == 1), face + bonus)


def disputa(autor, oposicao):
    """Oposição é CD inteira ou a rolagem ativa da outra parte."""
    a = _d20(autor)
    b = (0, _natural(oposicao)) if type(oposicao) is int else _d20(oposicao)
    if a[0] == b[0] == -1:
        return "dupla falha"
    if a < b:
        return "falha"
    return "empate" if a == b else "sucesso"


def perda_san(rolagem, cd):
    perda = {12: 2, 16: 4, 20: 6}[cd]
    return {"sucesso": 0, "empate": 1, "falha": perda}[disputa(rolagem, cd)]


@dataclass(frozen=True)
class Impacto:
    liquido: int
    pv: int
    lesao: str
    incapacitado: bool


def impacto(pv, bruto, protecao=0, *, interno=False, estrutura=False):
    """Também vale para exposição. Aplicar apenas se o alvo for acessível."""
    if _natural(protecao) > 3:
        raise ValueError("Proteção comum fora da escala 0–3")
    dano = max(0, _natural(bruto) - (0 if interno else protecao))
    resta = max(0, _natural(pv) - dano)
    if estrutura:
        return Impacto(dano, resta, "estrutural" if dano else "nenhuma", resta == 0)
    faixa = sum(dano >= limiar for limiar in (1, 4, 7, 10))
    grau = ("nenhuma", "leve", "séria", "grave", "crítica")[faixa]
    return Impacto(dano, resta, grau, resta == 0 or faixa == 4)


@dataclass(frozen=True)
class Resolucao:
    resultado: str
    premio: int
    efeito_excepcional: bool
    pe_apos_empate: int | None
    resposta_adversaria: int
    impacto: Impacto | None


def ataque(autor, defesa, perfil, faces, *, pv, protecao=0, pe=None,
           efeito=False, estrutura=False):
    """Ataque físico de dano. PE do iniciador após eventual custo voluntário.

    Em acerto certo indicar None em autor e defesa. Um resultado sem dano
    por falha devolve impacto None. Controle, SAN e exposição têm regras próprias.
    """
    if pe is not None:
        _natural(pe)
    if autor is None and defesa is None:
        resultado, margem, excepcional = "certo", 0, False
    else:
        resultado = disputa(autor, defesa)
        if resultado.endswith("falha"):
            return Resolucao(resultado, 0, False, pe, 0, None)
        rival = defesa if type(defesa) is int else _d20(defesa)[1]
        margem = _d20(autor)[1] - rival
        excepcional = autor[0] == 20
    resposta = 0
    if resultado == "empate":
        if pe is None or pe < 2:
            resposta = 1
        else:
            pe -= 2
    premio = 2 if margem >= 5 else 0
    if excepcional:
        premio = 0 if efeito else 3
    bruto = base(perfil, faces) + premio
    return Resolucao(resultado, premio, excepcional and efeito, pe, resposta,
                     impacto(pv, bruto, protecao, estrutura=estrutura))

