import os


def carregar_env():
    """Lê o arquivo .env da raiz do projeto e coloca as variáveis no ambiente
    (sem sobrescrever variáveis que já existam)."""
    raiz = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    caminho = os.path.join(raiz, ".env")
    if not os.path.isfile(caminho):
        return
    with open(caminho, encoding="utf-8") as arquivo:
        for linha in arquivo:
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            chave, valor = linha.split("=", 1)
            os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))
