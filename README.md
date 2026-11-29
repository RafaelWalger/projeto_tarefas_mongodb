# Sistema de Gerenciamento de Tarefas — MongoDB

Aplicação de console em **Python + MongoDB** para gerenciar usuários, categorias e
tarefas, com relatórios, inserção, remoção e atualização de documentos.

Este projeto é a continuação do trabalho da C2 (Oracle): as consultas SQL foram
substituídas por comandos nativos do MongoDB (`find`, `insert_one`, `update_one`,
`delete_one`, `count_documents` e `aggregate` com `$lookup`/`$group`), usando apenas
a biblioteca `pymongo` (sem ODM).

- **Disciplina:** Banco de Dados — **Professor:** Howard Roatti — **Semestre:** 2026/2
- **Grupo:** *Bernardo Pinotti Calenzani Simões, Rafael Walger Tovar, Kauã de Freitas*

## O que o sistema faz

| Menu | Funcionalidade |
|------|----------------|
| **Relatórios** | Resumo por usuário e por categoria (`$group` — sumarização) e listagem detalhada de tarefas (`$lookup` — junção de 3 coleções). |
| **Inserir documentos** | Cadastra usuários, categorias e tarefas, perguntando se deseja inserir mais. |
| **Remover documentos** | Lista, confirma e verifica referências: se o usuário/categoria tiver tarefas, avisa e oferece remover as tarefas vinculadas (coleção filha). |
| **Atualizar documentos** | Lista, permite alterar os campos (ENTER mantém o valor atual) e mostra o documento atualizado. |
| **Sair** | Encerra o programa. |

Ao iniciar, a *splash screen* mostra o nome do sistema, a quantidade de documentos de
cada coleção (`count_documents`) e os integrantes do grupo.

## Vídeo demonstrativo

Link do vídeo (YouTube): https://youtu.be/lUZmYVI6ZZc

## Modelo de dados

Diagrama relacional: [`diagrams/diagrama_relacional.mmd`](diagrams/diagrama_relacional.mmd)
(Mermaid) e a imagem exportada [`ImagemDiagramaRelacional.pdf`](diagrams/ImagemDiagramaRelacional.pdf).

Cada tabela do diagrama virou uma **coleção** com o mesmo nome no MongoDB:

| Coleção | Campos | Chave principal | Referências |
|---------|--------|-----------------|-------------|
| `usuario` | `id_usuario`, nome, email (único), cargo | `id_usuario` | — |
| `categoria` | `id_categoria`, nome, descricao | `id_categoria` | — |
| `tarefa` | `id_tarefa`, titulo, descricao, status, prioridade, data_criacao, data_conclusao, horas_gastas, `id_usuario`, `id_categoria` | `id_tarefa` | `id_usuario` → usuario, `id_categoria` → categoria |

Relacionamentos: um usuário tem várias tarefas (1:N); uma categoria tem várias tarefas (1:N).
As chaves são numéricas (como na C2) e protegidas por índices únicos; o próximo valor
é gerado pelo maior valor existente + 1.

## Estrutura do projeto

```
diagrams/                         diagrama relacional (Mermaid e PDF)
database/criar_tabelas.sql        script Oracle da C2 (origem dos dados da migração)
src/
  create_collections_and_data.py  script de criação das coleções (Oracle -> MongoDB)
  principal.py                    programa principal (menus)
  conexion/                       conexão com o MongoDB (e com o Oracle, só para a migração)
  controller/                     controladores: inserir, atualizar, remover, listar
  model/                          classes Usuario, Categoria e Tarefa
  reports/                        relatórios (pipelines de agregação)
  utils/                          menus, splash screen, entrada de dados e formatação
```

## Como executar no Linux

Todos os comandos abaixo são executados no terminal da VM da disciplina.

### 1. Subir os bancos de dados

```bash
cd ~/database_services
docker compose up -d
```

### 2. Entrar na pasta do projeto

Clone o repositório no Desktop e entre na pasta criada (ela tem o mesmo nome do
repositório):

```bash
cd ~/Desktop
git clone https://github.com/RafaelWalger/projeto_tarefas_mongodb.git
cd projeto_tarefas_mongodb
```

Confira com `ls` se aparecem `requirements.txt`, `src`, `README.md` e `.env.example`.
Se o projeto foi baixado como .zip pelo GitHub ("Code > Download ZIP"), extraia o arquivo
e entre na pasta extraída. Se ela tiver outra pasta com o mesmo nome dentro, entre também
nessa pasta interna.

**Todos os comandos dos passos seguintes devem ser executados dentro dessa pasta.**

### 3. Criar e ativar o ambiente virtual Python

Dentro da pasta do projeto:

```bash
python3 -m venv venv
source venv/bin/activate
```

O terminal passa a mostrar `(venv)` no início da linha.

### 4. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 5. Criar o arquivo de configuração `.env`

```bash
cp .env.example .env
```

O `.env.example` já vem com os dados de acesso dos bancos da VM da disciplina
(definidos em `~/database_services/docker-compose.yml`):

```
MONGO_HOST=localhost
MONGO_PORT=27017
MONGO_USER=mongoadmin
MONGO_PASSWORD=secret
MONGO_DB=labdatabase

ORACLE_USER=system
ORACLE_PASSWORD=oracle
ORACLE_SERVICE=XEPDB1
```

As variáveis `ORACLE_*` só são usadas na criação das coleções (passo 7), para ler os
dados da C2. Para alterar algum valor, use `nano .env` (salve com `Ctrl + O`, `Enter` e
saia com `Ctrl + X`).

### 6. Criar as tabelas da C2 no Oracle

O script de criação das coleções (passo 7) lê as tabelas do projeto da C2 no Oracle, por isso
elas precisam existir. Se já foram criadas na C2, pule este passo.

Com os contêineres em execução (passo 1):

1. Abra o DBeaver e pressione `Shift + Ctrl + N`.
2. Selecione o banco de dados **Oracle**.
3. Preencha **Password** = `oracle` e **Database** = `XEPDB1` (usuário `system`).
4. Clique em **Finish**.
5. No projeto, abra o arquivo [`database/criar_tabelas.sql`](database/criar_tabelas.sql) e copie todo o texto.
6. Clique uma vez na conexão `XEPDB1` e pressione `F3` para abrir um editor SQL.
7. Cole o script e pressione `Alt + X` para executar.

Isso cria as tabelas `usuario`, `categoria` e `tarefa` (e as sequences). Se aparecer o erro
`ORA-00955: name is already used by an existing object`, as tabelas já existiam e pode
seguir em frente.

### 7. Criar as coleções no MongoDB

```bash
python3 src/create_collections_and_data.py
```

O script:

1. conecta ao Oracle e lê as tabelas `usuario`, `categoria` e `tarefa` do projeto da C2;
2. conecta ao MongoDB e cria uma coleção com o mesmo nome de cada tabela (com os índices);
3. insere os registros do Oracle como documentos e mostra o total de cada coleção.

Se as tabelas do Oracle estiverem vazias (ou o Oracle não estiver disponível), as coleções
são criadas vazias e os dados podem ser cadastrados pelo menu **Inserir documentos**.

| Comando | O que faz |
|---------|-----------|
| `python3 src/create_collections_and_data.py --recriar` | Apaga e recria as coleções antes de migrar. |
| `python3 src/create_collections_and_data.py --sem-oracle` | Só cria as coleções vazias (sem acessar o Oracle). |

### 8. Executar o sistema

```bash
python3 src/principal.py
```

### Para executar novamente depois

Nas próximas vezes basta subir os bancos, entrar na pasta, ativar o ambiente virtual e
executar o sistema:

```bash
cd ~/database_services && docker compose up -d
cd ~/Desktop/projeto_tarefas_mongodb
source venv/bin/activate
python3 src/principal.py
```

### Problemas comuns

| Mensagem | Causa e solução |
|----------|-----------------|
| `Could not open requirements file` | O terminal não está na pasta do projeto. Volte ao passo 2. |
| `Authentication failed` ou `requires authentication` | Usuário/senha do MongoDB do `.env` diferentes dos da VM. Veja os valores corretos com `grep -rniE "mongo" ~/database_services` (`MONGO_INITDB_ROOT_USERNAME` e `MONGO_INITDB_ROOT_PASSWORD`) e ajuste `MONGO_USER` e `MONGO_PASSWORD` no `.env`. |
| `Não foi possível conectar ao MongoDB` | Os contêineres não estão em execução. Refaça o passo 1. |
| `ORA-00942: table or view does not exist` | As tabelas da C2 não existem no Oracle. Faça o passo 6 e rode o passo 7 novamente com `--recriar`. |

## Bibliotecas utilizadas

Listadas em `requirements.txt`:

- `pymongo` — execução dos comandos do MongoDB;
- `oracledb` — leitura das tabelas da C2, usada apenas pelo script de migração.

## Uso de IA

Os prompts utilizados estão registrados em [`PROMPTS.md`](PROMPTS.md).
