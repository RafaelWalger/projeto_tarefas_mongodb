import os
from urllib.parse import quote_plus

import pymongo

from conexion.env import carregar_env


class MongoQueries:
    """Conexão com o MongoDB. Uso:

        with MongoQueries() as mongo:
            mongo.db["usuario"].find({})
    """

    def __init__(self):
        carregar_env()
        self.host = os.getenv("MONGO_HOST", "localhost")
        self.porta = int(os.getenv("MONGO_PORT", "27017"))
        self.usuario = os.getenv("MONGO_USER", "")
        self.senha = os.getenv("MONGO_PASSWORD", "")
        self.nome_banco = os.getenv("MONGO_DB", "labdatabase")
        self.mongo_client = None
        self.db = None

    def _uri(self):
        uri = os.getenv("MONGO_URI")
        if uri:
            return uri
        if self.usuario:
            return "mongodb://{}:{}@{}:{}/".format(quote_plus(self.usuario), quote_plus(self.senha),
                                                    self.host, self.porta)
        return "mongodb://{}:{}/".format(self.host, self.porta)

    def connect(self):
        self.mongo_client = pymongo.MongoClient(self._uri(), serverSelectionTimeoutMS=5000)
        # força o teste da conexão agora (e não só na primeira consulta)
        self.mongo_client.admin.command("ping")
        self.db = self.mongo_client[self.nome_banco]
        return self

    def close(self):
        if self.mongo_client is not None:
            self.mongo_client.close()
        self.mongo_client = None
        self.db = None

    def __enter__(self):
        return self.connect()

    def __exit__(self, tipo_erro, erro, traceback):
        self.close()
        return False

    def proximo_id(self, colecao, campo):
        """Gera a próxima chave numérica (equivalente à SEQUENCE do Oracle):
        busca o maior valor do campo na coleção e soma 1."""
        documento = self.db[colecao].find_one({}, {campo: 1, "_id": 0}, sort=[(campo, pymongo.DESCENDING)])
        if not documento or documento.get(campo) is None:
            return 1
        return int(documento[campo]) + 1
