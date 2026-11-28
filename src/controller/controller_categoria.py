from conexion.mongo_queries import MongoQueries
from model.categoria import Categoria
from utils import mongo_utils as mu

COLECAO = "categoria"
_CAMPOS = {"_id": 0, "id_categoria": 1, "nome": 1, "descricao": 1}


class ControllerCategoria:

    def _montar(self, d):
        return Categoria(d["id_categoria"], d["nome"], d.get("descricao"))

    def listar(self):
        with MongoQueries() as mongo:
            documentos = list(mongo.db[COLECAO].find({}, _CAMPOS).sort("id_categoria", 1))
        return [self._montar(d) for d in documentos]

    def buscar(self, id_categoria):
        """Devolve a Categoria ou None se não existir."""
        with MongoQueries() as mongo:
            documento = mongo.db[COLECAO].find_one({"id_categoria": int(id_categoria)}, _CAMPOS)
        return self._montar(documento) if documento else None

    # ---- verificações de existência ----
    def existe_id(self, id_categoria):
        with MongoQueries() as mongo:
            return mongo.db[COLECAO].count_documents({"id_categoria": int(id_categoria)}) > 0

    def existe_nome(self, nome, ignorar_id=None):
        filtro = {"nome": mu.igual_sem_maiusculas(nome)}
        if ignorar_id is not None:
            filtro["id_categoria"] = {"$ne": int(ignorar_id)}
        with MongoQueries() as mongo:
            return mongo.db[COLECAO].count_documents(filtro) > 0

    def contar_dependentes(self, id_categoria):
        """Quantos documentos da coleção tarefa referenciam esta categoria."""
        with MongoQueries() as mongo:
            return mongo.db["tarefa"].count_documents({"id_categoria": int(id_categoria)})

    # ---- operações ----
    def inserir(self, categoria):
        if self.existe_nome(categoria.get_nome()):
            raise ValueError("Já existe uma categoria com este nome.")
        with MongoQueries() as mongo:
            novo_id = mongo.proximo_id(COLECAO, "id_categoria")
            mongo.db[COLECAO].insert_one({
                "id_categoria": novo_id,
                "nome": categoria.get_nome(),
                "descricao": mu.texto(categoria.get_descricao()),
            })
        categoria.set_id_categoria(novo_id)
        return categoria

    def atualizar(self, categoria):
        if not self.existe_id(categoria.get_id_categoria()):
            raise ValueError("Categoria não encontrada.")
        if self.existe_nome(categoria.get_nome(), ignorar_id=categoria.get_id_categoria()):
            raise ValueError("Já existe outra categoria com este nome.")
        with MongoQueries() as mongo:
            mongo.db[COLECAO].update_one(
                {"id_categoria": int(categoria.get_id_categoria())},
                {"$set": {
                    "nome": categoria.get_nome(),
                    "descricao": mu.texto(categoria.get_descricao()),
                }},
            )
        return categoria

    def excluir(self, id_categoria, excluir_dependentes=False):
        if not self.existe_id(id_categoria):
            raise ValueError("Categoria não encontrada.")
        if self.contar_dependentes(id_categoria) > 0 and not excluir_dependentes:
            raise ValueError("Esta categoria possui tarefas vinculadas e não pode ser removida.")
        with MongoQueries() as mongo:
            # primeiro os documentos filhos (tarefas), depois o pai (categoria)
            if excluir_dependentes:
                mongo.db["tarefa"].delete_many({"id_categoria": int(id_categoria)})
            mongo.db[COLECAO].delete_one({"id_categoria": int(id_categoria)})
