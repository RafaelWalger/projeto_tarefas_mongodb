import re
from datetime import date, datetime


def texto(valor):
    """Texto vazio vira None (equivalente ao NULL do banco relacional)."""
    if valor is None or str(valor).strip() == "":
        return None
    return str(valor)


def data(valor):
    """O MongoDB (BSON) não tem tipo só-data: grava como datetime à meia-noite."""
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor
    if isinstance(valor, date):
        return datetime(valor.year, valor.month, valor.day)
    raise ValueError("Data inválida: {}".format(valor))


def decimal(valor):
    if valor is None:
        return None
    return round(float(valor), 2)


def igual_sem_maiusculas(valor):
    """Filtro de igualdade ignorando maiúsculas/minúsculas
    (equivalente a upper(campo) = upper(valor) no SQL)."""
    return {"$regex": "^" + re.escape(valor) + "$", "$options": "i"}
