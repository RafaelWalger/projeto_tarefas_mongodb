"""
Script de criação das coleções do MongoDB (C3) a partir do projeto da C2 (Oracle).

Passos (item 4 do edital da C3):
  I.   conecta ao banco relacional Oracle
  II.  consulta cada uma das tabelas do projeto da C2 (usuario, categoria, tarefa)
  III. conecta ao MongoDB
  IV.  cria uma coleção com o mesmo nome de cada tabela
  V.   insere nas coleções os documentos correspondentes aos registros do Oracle

Uso (na raiz do projeto):
  python3 src/create_collections_and_data.py              cria as coleções e migra os dados
  python3 src/create_collections_and_data.py --recriar    apaga e recria as coleções antes
  python3 src/create_collections_and_data.py --sem-oracle só cria as coleções (vazias)
"""
import sys

from pymongo import ASCENDING, errors as mongo_errors

from conexion.mongo_queries import MongoQueries

# tabelas da C2 -> coleções da C3 (mesmo nome), na ordem pai -> filho
COLECOES = ["usuario", "categoria", "tarefa"]

# índices: os únicos garantem a integridade de entidade (papel da PK/UNIQUE do Oracle)
INDICES = {
    "usuario": [("id_usuario", True), ("email", True)],
    "categoria": [("id_categoria", True)],
    "tarefa": [("id_tarefa", True), ("id_usuario", False), ("id_categoria", False)],
}

# colunas NUMBER(6,2) que devem virar double no MongoDB
COLUNAS_DECIMAIS = {"horas_gastas"}


def criar_colecoes(mongo, recriar=False):
    existentes = mongo.db.list_collection_names()
    for colecao in COLECOES:
        if colecao in existentes and recriar:
            mongo.db.drop_collection(colecao)
            print("  - coleção '{}' apagada".format(colecao))
            existentes.remove(colecao)
        if colecao not in existentes:
            mongo.db.create_collection(colecao)
            print("  ✔ coleção '{}' criada".format(colecao))
        else:
            print("  • coleção '{}' já existia".format(colecao))
        for campo, unico in INDICES[colecao]:
            mongo.db[colecao].create_index([(campo, ASCENDING)], unique=unico)


def ler_tabelas_oracle():
    """Devolve {tabela: [documentos]} com os registros de cada tabela do Oracle."""
    from conexion.oracle_queries import OracleQueries

    dados = {}
    with OracleQueries() as oracle:
        for tabela in COLECOES:
            colunas, linhas = oracle.query("select * from " + tabela)
            colunas = [coluna.lower() for coluna in colunas]
            documentos = []
            for linha in linhas:
                documento = dict(zip(colunas, linha))
                for campo in COLUNAS_DECIMAIS & documento.keys():
                    if documento[campo] is not None:
                        documento[campo] = float(documento[campo])
                documentos.append(documento)
            dados[tabela] = documentos
            print("  ✔ {} registro(s) lido(s) da tabela {}".format(len(documentos), tabela))
    return dados


def inserir_documentos(mongo, dados):
    for colecao in COLECOES:
        documentos = dados.get(colecao, [])
        if not documentos:
            print("  • {}: nenhum registro para migrar".format(colecao))
            continue
        if mongo.db[colecao].count_documents({}) > 0:
            print("  • {}: coleção já possui documentos, migração ignorada "
                  "(use --recriar para recriar)".format(colecao))
            continue
        mongo.db[colecao].insert_many(documentos)
        print("  ✔ {}: {} documento(s) inserido(s)".format(colecao, len(documentos)))


def main(argumentos):
    recriar = "--recriar" in argumentos
    sem_oracle = "--sem-oracle" in argumentos

    dados = {}
    if not sem_oracle:
        print("\n[1/3] Lendo as tabelas do Oracle (projeto da C2)...")
        try:
            dados = ler_tabelas_oracle()
        except Exception as erro:  # Oracle indisponível ou tabelas inexistentes
            print("  ⚠ Não foi possível ler o Oracle: {}".format(erro))
            print("  ⚠ As coleções serão criadas vazias.")
            dados = {}

    with MongoQueries() as mongo:
        print("\n[2/3] Criando as coleções no MongoDB (banco '{}')...".format(mongo.nome_banco))
        criar_colecoes(mongo, recriar=recriar)
        print("\n[3/3] Inserindo os documentos...")
        inserir_documentos(mongo, dados)
        print("\nTotal de documentos por coleção:")
        for colecao in COLECOES:
            print("  {:<10} {:>6}".format(colecao, mongo.db[colecao].count_documents({})))
    print("\nConcluído.\n")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except mongo_errors.PyMongoError as erro:
        print("\n✖ Erro no MongoDB: {}".format(erro))
        print("Confira se o MongoDB está em execução e os dados MONGO_* do arquivo .env.")
        sys.exit(1)
