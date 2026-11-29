from conexion.mongo_queries import MongoQueries
from utils.interface import cabecalho, imprimir_tabela


def _sem_tarefa():
    """Verdadeiro se o documento (após $unwind com preserveNullAndEmptyArrays) não tem tarefa."""
    return {"$eq": [{"$ifNull": ["$tarefas.id_tarefa", None]}, None]}


def _pipeline_resumo(chave):
    """Agrupamento (sumarização) das tarefas por usuário ou por categoria.
    Equivale a: LEFT JOIN tarefa + GROUP BY + COUNT/SUM/AVG do SQL."""
    return [
        {"$lookup": {"from": "tarefa", "localField": chave,
                     "foreignField": chave, "as": "tarefas"}},
        {"$unwind": {"path": "$tarefas", "preserveNullAndEmptyArrays": True}},
        {"$group": {
            "_id": {"id": "$" + chave, "nome": "$nome"},
            "total_tarefas": {"$sum": {"$cond": [_sem_tarefa(), 0, 1]}},
            "concluidas": {"$sum": {"$cond": [{"$eq": ["$tarefas.status", "Concluida"]}, 1, 0]}},
            "total_horas": {"$sum": "$tarefas.horas_gastas"},
            "media_horas": {"$avg": "$tarefas.horas_gastas"},
        }},
        {"$project": {
            "_id": 0,
            "nome": "$_id.nome",
            "total_tarefas": 1,
            "concluidas": 1,
            "em_aberto": {"$subtract": ["$total_tarefas", "$concluidas"]},
            "total_horas": 1,
            "media_horas": {"$ifNull": ["$media_horas", 0]},
        }},
        {"$sort": {"total_horas": -1, "nome": 1}},
    ]


_PIPELINE_TAREFAS_DETALHADAS = [
    {"$lookup": {"from": "usuario", "localField": "id_usuario",
                 "foreignField": "id_usuario", "as": "usuario"}},
    {"$unwind": "$usuario"},
    {"$lookup": {"from": "categoria", "localField": "id_categoria",
                 "foreignField": "id_categoria", "as": "categoria"}},
    {"$unwind": "$categoria"},
    {"$project": {
        "_id": 0,
        "id": "$id_tarefa",
        "titulo": 1,
        "usuario": "$usuario.nome",
        "categoria": "$categoria.nome",
        "prioridade": 1,
        "status": 1,
        "criada_em": "$data_criacao",
        "concluida_em": "$data_conclusao",
        "horas": "$horas_gastas",
    }},
    {"$sort": {"id": 1}},
]


class Relatorios:

    def _executar(self, colecao, pipeline, colunas, titulo_relatorio):
        with MongoQueries() as mongo:
            documentos = list(mongo.db[colecao].aggregate(pipeline))
        cabecalho(titulo_relatorio)
        if not documentos:
            print("\nNenhum documento encontrado.")
            return
        linhas = [[d.get(campo) for campo, _ in colunas] for d in documentos]
        print()
        imprimir_tabela([rotulo for _, rotulo in colunas], linhas)
        print("Total de linhas: {}".format(len(linhas)))

    def tarefas_por_usuario(self):
        colunas = [("nome", "USUARIO"), ("total_tarefas", "TOTAL_TAREFAS"),
                   ("concluidas", "CONCLUIDAS"), ("total_horas", "TOTAL_HORAS"),
                   ("media_horas", "MEDIA_HORAS")]
        self._executar("usuario", _pipeline_resumo("id_usuario"), colunas,
                       "RESUMO DE TAREFAS POR USUÁRIO")

    def tarefas_por_categoria(self):
        colunas = [("nome", "CATEGORIA"), ("total_tarefas", "TOTAL_TAREFAS"),
                   ("concluidas", "CONCLUIDAS"), ("em_aberto", "EM_ABERTO"),
                   ("total_horas", "TOTAL_HORAS")]
        pipeline = _pipeline_resumo("id_categoria")
        # mesma ordenação do relatório da C2: mais tarefas primeiro
        pipeline[-1] = {"$sort": {"total_tarefas": -1, "nome": 1}}
        self._executar("categoria", pipeline, colunas, "RESUMO DE TAREFAS POR CATEGORIA")

    def tarefas_detalhadas(self):
        colunas = [("id", "ID"), ("titulo", "TITULO"), ("usuario", "USUARIO"),
                   ("categoria", "CATEGORIA"), ("prioridade", "PRIORIDADE"),
                   ("status", "STATUS"), ("criada_em", "CRIADA_EM"),
                   ("concluida_em", "CONCLUIDA_EM"), ("horas", "HORAS")]
        self._executar("tarefa", _PIPELINE_TAREFAS_DETALHADAS, colunas,
                       "LISTAGEM DETALHADA DE TAREFAS")
