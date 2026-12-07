"""Testes básicos da API usando o TestClient do FastAPI.

Cada execução usa um banco SQLite temporário, definido pela variável de
ambiente ESTOQUE_DB_PATH antes de importar a aplicação.
"""

import os
import tempfile

# Banco temporário: precisa ser definido ANTES de importar o app
_arquivo_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_arquivo_tmp.close()
os.environ["ESTOQUE_DB_PATH"] = _arquivo_tmp.name

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)


def _criar_fornecedor():
    resp = client.post("/fornecedores", json={"nome": "Fornecedor Teste", "cnpj": "00.000.000/0001-00"})
    assert resp.status_code == 201
    return resp.json()["id"]


def _criar_produto(fornecedor_id, estoque=5, minimo=10, sku="TESTE-001"):
    resp = client.post(
        "/produtos",
        json={
            "nome": "Produto Teste",
            "sku": sku,
            "preco_custo": 10.0,
            "estoque_atual": estoque,
            "estoque_minimo": minimo,
            "fornecedor_id": fornecedor_id,
        },
    )
    assert resp.status_code == 201
    return resp.json()


def test_raiz_ok():
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_fluxo_completo_pedido_recebido_entra_no_estoque():
    fornecedor_id = _criar_fornecedor()
    produto = _criar_produto(fornecedor_id, estoque=5, minimo=10)

    # Produto começa com estoque baixo (5 <= 10)
    baixo = client.get("/produtos/estoque-baixo").json()
    assert any(p["id"] == produto["id"] for p in baixo)

    # Cria o pedido e aprova
    pedido = client.post(
        "/pedidos",
        json={
            "produto_id": produto["id"],
            "fornecedor_id": fornecedor_id,
            "quantidade": 20,
            "preco_unitario": 9.5,
        },
    )
    assert pedido.status_code == 201
    pedido = pedido.json()
    assert pedido["status"] == "PENDENTE"
    assert pedido["valor_total"] == 190.0

    resp = client.patch(f"/pedidos/{pedido['id']}/status", json={"status": "APROVADO"})
    assert resp.status_code == 200

    # Ao receber, o estoque sobe de 5 para 25
    resp = client.patch(f"/pedidos/{pedido['id']}/status", json={"status": "RECEBIDO"})
    assert resp.status_code == 200
    produto_atual = client.get(f"/produtos/{produto['id']}").json()
    assert produto_atual["estoque_atual"] == 25
    assert produto_atual["estoque_baixo"] is False

    # Pedido recebido não pode mudar de status de novo
    resp = client.patch(f"/pedidos/{pedido['id']}/status", json={"status": "CANCELADO"})
    assert resp.status_code == 409


def test_validacoes_e_erros():
    # SKU duplicado
    fornecedor_id = _criar_fornecedor()
    _criar_produto(fornecedor_id, sku="TESTE-002")
    resp = client.post(
        "/produtos",
        json={"nome": "Outro", "sku": "TESTE-002"},
    )
    assert resp.status_code == 409

    # Quantidade zero é inválida (validação do Pydantic)
    resp = client.post(
        "/pedidos",
        json={"produto_id": 1, "fornecedor_id": fornecedor_id, "quantidade": 0, "preco_unitario": 1},
    )
    assert resp.status_code == 422

    # Produto inexistente no pedido
    resp = client.post(
        "/pedidos",
        json={"produto_id": 99999, "fornecedor_id": fornecedor_id, "quantidade": 1, "preco_unitario": 1},
    )
    assert resp.status_code == 404


def test_resumo():
    resp = client.get("/resumo")
    assert resp.status_code == 200
    dados = resp.json()
    assert dados["total_produtos"] >= 1
    assert dados["total_fornecedores"] >= 1
    assert "pedidos_por_status" in dados
