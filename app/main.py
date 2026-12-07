"""API de Gestão de Estoque e Pedidos de Compra.

API REST construída com FastAPI + SQLite para controlar produtos,
fornecedores e pedidos de compra de uma pequena operação — o tipo de
controle que, em muitas empresas, ainda é feito em planilhas soltas.

Como rodar:
    uvicorn app.main:app --reload
Documentação interativa (Swagger): http://127.0.0.1:8000/docs
"""

from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException

from . import database
from .schemas import (
    FornecedorCreate,
    FornecedorOut,
    PedidoCreate,
    PedidoOut,
    PedidoStatusUpdate,
    ProdutoCreate,
    ProdutoOut,
    ProdutoUpdate,
    StatusPedido,
)

app = FastAPI(
    title="API de Gestão de Estoque e Pedidos",
    description="Controle de produtos, fornecedores, pedidos de compra e indicadores de estoque.",
    version="1.0.0",
)


# Cria as tabelas ao iniciar a aplicação
database.criar_tabelas()


def agora_iso() -> str:
    """Data/hora atual em formato ISO (UTC)."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _produto_out(linha) -> dict:
    """Converte uma linha do banco em resposta, marcando estoque baixo."""
    produto = dict(linha)
    produto["estoque_baixo"] = produto["estoque_atual"] <= produto["estoque_minimo"]
    return produto


def _pedido_out(linha) -> dict:
    """Converte uma linha de pedido incluindo o valor total calculado."""
    pedido = dict(linha)
    pedido["valor_total"] = round(pedido["quantidade"] * pedido["preco_unitario"], 2)
    return pedido


# ------------------------------ Saúde ------------------------------

@app.get("/", tags=["Saúde"])
def raiz():
    """Verificação simples de que a API está no ar."""
    return {"status": "ok", "servico": "api-gestao-estoque-pedidos"}


# --------------------------- Fornecedores ---------------------------

@app.post("/fornecedores", response_model=FornecedorOut, status_code=201, tags=["Fornecedores"])
def criar_fornecedor(dados: FornecedorCreate):
    conn = database.conectar()
    try:
        cur = conn.execute(
            "INSERT INTO fornecedores (nome, cnpj, email, telefone) VALUES (?, ?, ?, ?)",
            (dados.nome, dados.cnpj, dados.email, dados.telefone),
        )
        conn.commit()
        linha = conn.execute("SELECT * FROM fornecedores WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(linha)
    finally:
        conn.close()


@app.get("/fornecedores", response_model=list[FornecedorOut], tags=["Fornecedores"])
def listar_fornecedores():
    conn = database.conectar()
    try:
        linhas = conn.execute("SELECT * FROM fornecedores ORDER BY nome").fetchall()
        return [dict(l) for l in linhas]
    finally:
        conn.close()


@app.get("/fornecedores/{fornecedor_id}", response_model=FornecedorOut, tags=["Fornecedores"])
def buscar_fornecedor(fornecedor_id: int):
    conn = database.conectar()
    try:
        linha = conn.execute("SELECT * FROM fornecedores WHERE id = ?", (fornecedor_id,)).fetchone()
        if linha is None:
            raise HTTPException(status_code=404, detail="Fornecedor não encontrado")
        return dict(linha)
    finally:
        conn.close()


# ----------------------------- Produtos -----------------------------

@app.post("/produtos", response_model=ProdutoOut, status_code=201, tags=["Produtos"])
def criar_produto(dados: ProdutoCreate):
    conn = database.conectar()
    try:
        if conn.execute("SELECT 1 FROM produtos WHERE sku = ?", (dados.sku,)).fetchone():
            raise HTTPException(status_code=409, detail=f"Já existe um produto com o SKU {dados.sku}")
        if dados.fornecedor_id is not None and not conn.execute(
            "SELECT 1 FROM fornecedores WHERE id = ?", (dados.fornecedor_id,)
        ).fetchone():
            raise HTTPException(status_code=404, detail="Fornecedor do produto não encontrado")
        cur = conn.execute(
            """INSERT INTO produtos
               (nome, sku, unidade, preco_custo, estoque_atual, estoque_minimo, fornecedor_id)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (dados.nome, dados.sku, dados.unidade, dados.preco_custo,
             dados.estoque_atual, dados.estoque_minimo, dados.fornecedor_id),
        )
        conn.commit()
        linha = conn.execute("SELECT * FROM produtos WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _produto_out(linha)
    finally:
        conn.close()


@app.get("/produtos", response_model=list[ProdutoOut], tags=["Produtos"])
def listar_produtos():
    conn = database.conectar()
    try:
        linhas = conn.execute("SELECT * FROM produtos ORDER BY nome").fetchall()
        return [_produto_out(l) for l in linhas]
    finally:
        conn.close()


@app.get("/produtos/estoque-baixo", response_model=list[ProdutoOut], tags=["Produtos"])
def listar_estoque_baixo():
    """Produtos com estoque atual igual ou abaixo do estoque mínimo."""
    conn = database.conectar()
    try:
        linhas = conn.execute(
            "SELECT * FROM produtos WHERE estoque_atual <= estoque_minimo ORDER BY nome"
        ).fetchall()
        return [_produto_out(l) for l in linhas]
    finally:
        conn.close()


@app.get("/produtos/{produto_id}", response_model=ProdutoOut, tags=["Produtos"])
def buscar_produto(produto_id: int):
    conn = database.conectar()
    try:
        linha = conn.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
        if linha is None:
            raise HTTPException(status_code=404, detail="Produto não encontrado")
        return _produto_out(linha)
    finally:
        conn.close()


@app.put("/produtos/{produto_id}", response_model=ProdutoOut, tags=["Produtos"])
def atualizar_produto(produto_id: int, dados: ProdutoUpdate):
    conn = database.conectar()
    try:
        if not conn.execute("SELECT 1 FROM produtos WHERE id = ?", (produto_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Produto não encontrado")
        outro = conn.execute(
            "SELECT 1 FROM produtos WHERE sku = ? AND id != ?", (dados.sku, produto_id)
        ).fetchone()
        if outro:
            raise HTTPException(status_code=409, detail=f"Já existe outro produto com o SKU {dados.sku}")
        conn.execute(
            """UPDATE produtos SET nome = ?, sku = ?, unidade = ?, preco_custo = ?,
               estoque_atual = ?, estoque_minimo = ?, fornecedor_id = ? WHERE id = ?""",
            (dados.nome, dados.sku, dados.unidade, dados.preco_custo,
             dados.estoque_atual, dados.estoque_minimo, dados.fornecedor_id, produto_id),
        )
        conn.commit()
        linha = conn.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
        return _produto_out(linha)
    finally:
        conn.close()


@app.delete("/produtos/{produto_id}", status_code=204, tags=["Produtos"])
def remover_produto(produto_id: int):
    conn = database.conectar()
    try:
        if conn.execute("SELECT 1 FROM pedidos WHERE produto_id = ?", (produto_id,)).fetchone():
            raise HTTPException(status_code=409, detail="Produto possui pedidos e não pode ser removido")
        cur = conn.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Produto não encontrado")
        return None
    finally:
        conn.close()


# ------------------------------ Pedidos ------------------------------

@app.post("/pedidos", response_model=PedidoOut, status_code=201, tags=["Pedidos"])
def criar_pedido(dados: PedidoCreate):
    """Cria um pedido de compra com status inicial PENDENTE."""
    conn = database.conectar()
    try:
        if not conn.execute("SELECT 1 FROM produtos WHERE id = ?", (dados.produto_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Produto não encontrado")
        if not conn.execute("SELECT 1 FROM fornecedores WHERE id = ?", (dados.fornecedor_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Fornecedor não encontrado")
        agora = agora_iso()
        cur = conn.execute(
            """INSERT INTO pedidos
               (produto_id, fornecedor_id, quantidade, preco_unitario, status, data_criacao, data_atualizacao)
               VALUES (?, ?, ?, ?, 'PENDENTE', ?, ?)""",
            (dados.produto_id, dados.fornecedor_id, dados.quantidade, dados.preco_unitario, agora, agora),
        )
        conn.commit()
        linha = conn.execute("SELECT * FROM pedidos WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _pedido_out(linha)
    finally:
        conn.close()


@app.get("/pedidos", response_model=list[PedidoOut], tags=["Pedidos"])
def listar_pedidos(status: StatusPedido | None = None):
    """Lista pedidos, com filtro opcional por status (ex.: ?status=PENDENTE)."""
    conn = database.conectar()
    try:
        if status is not None:
            linhas = conn.execute(
                "SELECT * FROM pedidos WHERE status = ? ORDER BY id", (status.value,)
            ).fetchall()
        else:
            linhas = conn.execute("SELECT * FROM pedidos ORDER BY id").fetchall()
        return [_pedido_out(l) for l in linhas]
    finally:
        conn.close()


@app.get("/pedidos/{pedido_id}", response_model=PedidoOut, tags=["Pedidos"])
def buscar_pedido(pedido_id: int):
    conn = database.conectar()
    try:
        linha = conn.execute("SELECT * FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
        if linha is None:
            raise HTTPException(status_code=404, detail="Pedido não encontrado")
        return _pedido_out(linha)
    finally:
        conn.close()


@app.patch("/pedidos/{pedido_id}/status", response_model=PedidoOut, tags=["Pedidos"])
def atualizar_status_pedido(pedido_id: int, dados: PedidoStatusUpdate):
    """Atualiza o status do pedido.

    Ao marcar um pedido como RECEBIDO, a quantidade comprada entra
    automaticamente no estoque do produto (uma única vez).
    Pedidos já RECEBIDOS ou CANCELADOS não mudam mais de status.
    """
    conn = database.conectar()
    try:
        linha = conn.execute("SELECT * FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
        if linha is None:
            raise HTTPException(status_code=404, detail="Pedido não encontrado")
        status_atual = linha["status"]
        if status_atual in (StatusPedido.RECEBIDO.value, StatusPedido.CANCELADO.value):
            raise HTTPException(
                status_code=409,
                detail=f"Pedido já está {status_atual} e não pode mudar de status",
            )
        novo_status = dados.status.value
        if novo_status == StatusPedido.RECEBIDO.value:
            conn.execute(
                "UPDATE produtos SET estoque_atual = estoque_atual + ? WHERE id = ?",
                (linha["quantidade"], linha["produto_id"]),
            )
        conn.execute(
            "UPDATE pedidos SET status = ?, data_atualizacao = ? WHERE id = ?",
            (novo_status, agora_iso(), pedido_id),
        )
        conn.commit()
        atualizada = conn.execute("SELECT * FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
        return _pedido_out(atualizada)
    finally:
        conn.close()


# ------------------------------ Resumo ------------------------------

@app.get("/resumo", tags=["Indicadores"])
def resumo():
    """Indicadores gerais: totais, pedidos por status e alertas de estoque."""
    conn = database.conectar()
    try:
        total_produtos = conn.execute("SELECT COUNT(*) c FROM produtos").fetchone()["c"]
        total_fornecedores = conn.execute("SELECT COUNT(*) c FROM fornecedores").fetchone()["c"]
        pedidos_por_status = {
            l["status"]: l["c"]
            for l in conn.execute("SELECT status, COUNT(*) c FROM pedidos GROUP BY status").fetchall()
        }
        valor_pedidos = conn.execute(
            "SELECT COALESCE(SUM(quantidade * preco_unitario), 0) v FROM pedidos WHERE status != 'CANCELADO'"
        ).fetchone()["v"]
        valor_estoque = conn.execute(
            "SELECT COALESCE(SUM(estoque_atual * preco_custo), 0) v FROM produtos"
        ).fetchone()["v"]
        qtd_estoque_baixo = conn.execute(
            "SELECT COUNT(*) c FROM produtos WHERE estoque_atual <= estoque_minimo"
        ).fetchone()["c"]
        return {
            "total_produtos": total_produtos,
            "total_fornecedores": total_fornecedores,
            "pedidos_por_status": pedidos_por_status,
            "valor_total_pedidos": round(valor_pedidos, 2),
            "valor_em_estoque": round(valor_estoque, 2),
            "produtos_estoque_baixo": qtd_estoque_baixo,
        }
    finally:
        conn.close()
