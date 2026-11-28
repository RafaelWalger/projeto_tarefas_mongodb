from conexion.mongo_queries import MongoQueries
from controller.controller_categoria import ControllerCategoria
from controller.controller_usuario import ControllerUsuario
from model.categoria import Categoria
from model.tarefa import Tarefa
from model.usuario import Usuario
from utils import mongo_utils as mu

COLECAO = "tarefa"


def _pipeline_tarefa(filtro=None):
    """Junção tarefa + usuario + categoria (equivalente ao JOIN do SQL)."""
    pipeline = []
    if filtro:
        pipeline.append({"$match": filtro})
    pipeline += [
        {"$lookup": {"from": "usuario", "localField": "id_usuario",
                     "foreignField": "id_usuario", "as": "usuario"}},
        {"$unwind": "$usuario"},
        {"$lookup": {"from": "categoria", "localField": "id_categoria",
                     "foreignField": "id_categoria", "as": "categoria"}},
        {"$unwind": "$categoria"},
        {"$sort": {"id_tarefa": 1}},
        {"$project": {"_id": 0, "usuario._id": 0, "categoria._id": 0}},
    ]
    return pipeline


class ControllerTarefa:

    def _montar(self, d):
        u = d["usuario"]
        c = d["categoria"]
        usuario = Usuario(u["id_usuario"], u["nome"], u["email"], u.get("cargo"))
        categoria = Categoria(c["id_categoria"], c["nome"], c.get("descricao"))
        return Tarefa(d["id_tarefa"], d["titulo"], d.get("descricao"), d["status"],
                      d["prioridade"], d["data_criacao"], d.get("data_conclusao"),
                      d.get("horas_gastas", 0), usuario, categoria)

    def listar(self):
        with MongoQueries() as mongo:
            documentos = list(mongo.db[COLECAO].aggregate(_pipeline_tarefa()))
        return [self._montar(d) for d in documentos]

    def buscar(self, id_tarefa):
        """Devolve a Tarefa ou None se não existir."""
        with MongoQueries() as mongo:
            documentos = list(mongo.db[COLECAO].aggregate(
                _pipeline_tarefa({"id_tarefa": int(id_tarefa)})))
        return self._montar(documentos[0]) if documentos else None

    # ---- verificações de existência ----
    def existe_id(self, id_tarefa):
        with MongoQueries() as mongo:
            return mongo.db[COLECAO].count_documents({"id_tarefa": int(id_tarefa)}) > 0

    def contar_dependentes(self, id_tarefa):
        # nenhuma coleção referencia tarefa
        return 0

    def _validar_chaves_estrangeiras(self, tarefa):
        if not ControllerUsuario().existe_id(tarefa.get_usuario().get_id_usuario()):
            raise ValueError("O usuário informado não existe.")
        if not ControllerCategoria().existe_id(tarefa.get_categoria().get_id_categoria()):
            raise ValueError("A categoria informada não existe.")

    def _documento(self, tarefa):
        """Campos da tarefa no formato do documento MongoDB (sem a chave)."""
        return {
            "titulo": tarefa.get_titulo(),
            "descricao": mu.texto(tarefa.get_descricao()),
            "status": tarefa.get_status(),
            "prioridade": tarefa.get_prioridade(),
            "data_criacao": mu.data(tarefa.get_data_criacao()),
            "data_conclusao": mu.data(tarefa.get_data_conclusao()),
            "horas_gastas": mu.decimal(tarefa.get_horas_gastas()),
            "id_usuario": int(tarefa.get_usuario().get_id_usuario()),
            "id_categoria": int(tarefa.get_categoria().get_id_categoria()),
        }

    # ---- operações ----
    def inserir(self, tarefa):
        self._validar_chaves_estrangeiras(tarefa)
        with MongoQueries() as mongo:
            novo_id = mongo.proximo_id(COLECAO, "id_tarefa")
            documento = {"id_tarefa": novo_id}
            documento.update(self._documento(tarefa))
            mongo.db[COLECAO].insert_one(documento)
        tarefa.set_id_tarefa(novo_id)
        return tarefa

    def atualizar(self, tarefa):
        if not self.existe_id(tarefa.get_id_tarefa()):
            raise ValueError("Tarefa não encontrada.")
        self._validar_chaves_estrangeiras(tarefa)
        with MongoQueries() as mongo:
            mongo.db[COLECAO].update_one({"id_tarefa": int(tarefa.get_id_tarefa())},
                                         {"$set": self._documento(tarefa)})
        return tarefa

    def excluir(self, id_tarefa, excluir_dependentes=False):
        if not self.existe_id(id_tarefa):
            raise ValueError("Tarefa não encontrada.")
        with MongoQueries() as mongo:
            mongo.db[COLECAO].delete_one({"id_tarefa": int(id_tarefa)})
