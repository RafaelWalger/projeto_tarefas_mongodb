from conexion.mongo_queries import MongoQueries
from model.usuario import Usuario
from utils import mongo_utils as mu

COLECAO = "usuario"
_CAMPOS = {"_id": 0, "id_usuario": 1, "nome": 1, "email": 1, "cargo": 1}


class ControllerUsuario:

    def _montar(self, d):
        return Usuario(d["id_usuario"], d["nome"], d["email"], d.get("cargo"))

    def listar(self):
        with MongoQueries() as mongo:
            documentos = list(mongo.db[COLECAO].find({}, _CAMPOS).sort("id_usuario", 1))
        return [self._montar(d) for d in documentos]

    def buscar(self, id_usuario):
        """Devolve o Usuario ou None se não existir."""
        with MongoQueries() as mongo:
            documento = mongo.db[COLECAO].find_one({"id_usuario": int(id_usuario)}, _CAMPOS)
        return self._montar(documento) if documento else None

    # ---- verificações de existência ----
    def existe_id(self, id_usuario):
        with MongoQueries() as mongo:
            return mongo.db[COLECAO].count_documents({"id_usuario": int(id_usuario)}) > 0

    def existe_email(self, email, ignorar_id=None):
        filtro = {"email": mu.igual_sem_maiusculas(email)}
        if ignorar_id is not None:
            filtro["id_usuario"] = {"$ne": int(ignorar_id)}
        with MongoQueries() as mongo:
            return mongo.db[COLECAO].count_documents(filtro) > 0

    def contar_dependentes(self, id_usuario):
        """Quantos documentos da coleção tarefa referenciam este usuário."""
        with MongoQueries() as mongo:
            return mongo.db["tarefa"].count_documents({"id_usuario": int(id_usuario)})

    # ---- operações ----
    def inserir(self, usuario):
        if self.existe_email(usuario.get_email()):
            raise ValueError("Já existe um usuário cadastrado com este e-mail.")
        with MongoQueries() as mongo:
            novo_id = mongo.proximo_id(COLECAO, "id_usuario")
            mongo.db[COLECAO].insert_one({
                "id_usuario": novo_id,
                "nome": usuario.get_nome(),
                "email": usuario.get_email(),
                "cargo": mu.texto(usuario.get_cargo()),
            })
        usuario.set_id_usuario(novo_id)
        return usuario

    def atualizar(self, usuario):
        if not self.existe_id(usuario.get_id_usuario()):
            raise ValueError("Usuário não encontrado.")
        if self.existe_email(usuario.get_email(), ignorar_id=usuario.get_id_usuario()):
            raise ValueError("Já existe outro usuário com este e-mail.")
        with MongoQueries() as mongo:
            mongo.db[COLECAO].update_one(
                {"id_usuario": int(usuario.get_id_usuario())},
                {"$set": {
                    "nome": usuario.get_nome(),
                    "email": usuario.get_email(),
                    "cargo": mu.texto(usuario.get_cargo()),
                }},
            )
        return usuario

    def excluir(self, id_usuario, excluir_dependentes=False):
        if not self.existe_id(id_usuario):
            raise ValueError("Usuário não encontrado.")
        if self.contar_dependentes(id_usuario) > 0 and not excluir_dependentes:
            raise ValueError("Este usuário possui tarefas vinculadas e não pode ser removido.")
        with MongoQueries() as mongo:
            # primeiro os documentos filhos (tarefas), depois o pai (usuário)
            if excluir_dependentes:
                mongo.db["tarefa"].delete_many({"id_usuario": int(id_usuario)})
            mongo.db[COLECAO].delete_one({"id_usuario": int(id_usuario)})
