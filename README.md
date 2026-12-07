# API de Gestão de Estoque e Pedidos de Compra

API REST em **Python + FastAPI + SQLite** para controlar produtos, fornecedores e pedidos de compra, com consulta de estoque baixo e indicadores da operação.

## O problema que resolve

Em operações de logística e compras, é muito comum o controle de estoque e de pedidos ser feito em planilhas soltas: ninguém sabe ao certo o que está acabando, quais pedidos estão pendentes e quanto já foi gasto com fornecedores. Esta API centraliza essas informações em um sistema simples, com regras claras:

- Produto com estoque igual ou abaixo do mínimo aparece como **estoque baixo**;
- Pedido de compra nasce **PENDENTE** e segue o fluxo `PENDENTE → APROVADO → RECEBIDO` (ou `CANCELADO`);
- Quando o pedido é **RECEBIDO**, a quantidade entra automaticamente no estoque;
- O endpoint de **resumo** mostra os indicadores da operação em uma única chamada.

## Tecnologias

- **Python 3.11+**
- **FastAPI** — framework web e documentação automática (Swagger)
- **Pydantic** — validação dos dados de entrada
- **SQLite** (biblioteca padrão `sqlite3`) — banco local, sem servidor externo
- **Uvicorn** — servidor da aplicação
- **Pytest + TestClient** — testes automatizados

## Estrutura do projeto

```
api-gestao-estoque-pedidos/
├── app/
│   ├── main.py       # Endpoints da API (rotas e regras de negócio)
│   ├── schemas.py    # Modelos de entrada/saída e validações (Pydantic)
│   └── database.py   # Conexão com o SQLite e criação das tabelas
├── tests/
│   └── test_api.py   # Testes automatizados dos principais fluxos
├── requirements.txt
└── README.md
```

## Como rodar

```bash
# 1. Clonar o repositório
git clone https://github.com/ErickWilker/api-gestao-estoque-pedidos.git
cd api-gestao-estoque-pedidos

# 2. Criar e ativar um ambiente virtual
python -m venv .venv
source .venv/bin/activate      # Linux/Mac
# .venv\Scripts\activate       # Windows

# 3. Instalar as dependências
pip install -r requirements.txt

# 4. Subir a API
uvicorn app.main:app --reload
```

A API fica disponível em **http://127.0.0.1:8000** e a documentação interativa (Swagger) em **http://127.0.0.1:8000/docs** — por ela dá para testar todos os endpoints pelo navegador.

> O banco `estoque.db` é criado automaticamente na primeira execução. Para usar outro arquivo, defina a variável `ESTOQUE_DB_PATH`.

## Endpoints

| Método | Rota | Descrição |
|---|---|---|
| GET | `/` | Status da API |
| POST | `/fornecedores` | Cadastrar fornecedor |
| GET | `/fornecedores` | Listar fornecedores |
| GET | `/fornecedores/{id}` | Buscar fornecedor |
| POST | `/produtos` | Cadastrar produto |
| GET | `/produtos` | Listar produtos |
| GET | `/produtos/estoque-baixo` | Produtos com estoque baixo |
| GET | `/produtos/{id}` | Buscar produto |
| PUT | `/produtos/{id}` | Atualizar produto |
| DELETE | `/produtos/{id}` | Remover produto (sem pedidos) |
| POST | `/pedidos` | Criar pedido de compra (PENDENTE) |
| GET | `/pedidos` | Listar pedidos (filtro `?status=`) |
| GET | `/pedidos/{id}` | Buscar pedido |
| PATCH | `/pedidos/{id}/status` | Aprovar, receber ou cancelar |
| GET | `/resumo` | Indicadores da operação |

## Exemplos de uso (curl)

**Cadastrar fornecedor**

```bash
curl -X POST http://127.0.0.1:8000/fornecedores \
  -H "Content-Type: application/json" \
  -d '{"nome": "Papelaria Central LTDA", "cnpj": "12.345.678/0001-90", "email": "contato@fornecedor.com"}'
```

**Cadastrar produto**

```bash
curl -X POST http://127.0.0.1:8000/produtos \
  -H "Content-Type: application/json" \
  -d '{"nome": "Caixa de papelão 40x40", "sku": "CX-PAP-40", "preco_custo": 3.50, "estoque_atual": 20, "estoque_minimo": 50, "fornecedor_id": 1}'
```

**Criar pedido de compra**

```bash
curl -X POST http://127.0.0.1:8000/pedidos \
  -H "Content-Type: application/json" \
  -d '{"produto_id": 1, "fornecedor_id": 1, "quantidade": 100, "preco_unitario": 3.20}'
```

**Aprovar e receber o pedido** (ao receber, o estoque é atualizado)

```bash
curl -X PATCH http://127.0.0.1:8000/pedidos/1/status \
  -H "Content-Type: application/json" \
  -d '{"status": "APROVADO"}'

curl -X PATCH http://127.0.0.1:8000/pedidos/1/status \
  -H "Content-Type: application/json" \
  -d '{"status": "RECEBIDO"}'
```

**Consultar estoque baixo e o resumo**

```bash
curl http://127.0.0.1:8000/produtos/estoque-baixo
curl http://127.0.0.1:8000/resumo
```

Exemplo de resposta do `/resumo`:

```json
{
  "total_produtos": 1,
  "total_fornecedores": 1,
  "pedidos_por_status": {"PENDENTE": 1},
  "valor_total_pedidos": 320.0,
  "valor_em_estoque": 70.0,
  "produtos_estoque_baixo": 1
}
```

## Testes

```bash
pytest -q
```

Os testes usam um banco SQLite temporário e cobrem o fluxo completo (cadastro → pedido → aprovação → recebimento com entrada no estoque), validações e o endpoint de resumo.

## Funcionalidades

- [x] CRUD de fornecedores e produtos (com SKU único)
- [x] Pedidos de compra com fluxo de status e valor total calculado
- [x] Entrada automática no estoque ao receber o pedido
- [x] Consulta de produtos com estoque baixo
- [x] Indicadores: totais, pedidos por status, valor em pedidos e em estoque
- [x] Validações de entrada e erros claros (404, 409, 422)
- [x] Documentação automática no Swagger

## Próximos passos

- Autenticação com JWT e perfis de usuário
- Paginação nas listagens
- Relatório de compras por fornecedor e por período
- Dockerfile para facilitar a implantação
- Versão com SQLAlchemy e PostgreSQL

---

Desenvolvido por **Erick Wilker** — Desenvolvedor de Software Júnior, em busca da primeira oportunidade remota.
