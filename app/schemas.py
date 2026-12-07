"""Modelos de entrada e saída da API (validação com Pydantic).

Separar os schemas do restante do código deixa claro quais dados a API
aceita e devolve, e o FastAPI usa essas classes para validar as
requisições automaticamente (ex.: quantidade precisa ser maior que zero).
"""

from enum import Enum

from pydantic import BaseModel, Field


class StatusPedido(str, Enum):
    """Status possíveis de um pedido de compra."""

    PENDENTE = "PENDENTE"
    APROVADO = "APROVADO"
    RECEBIDO = "RECEBIDO"
    CANCELADO = "CANCELADO"


# ------------------------- Fornecedores -------------------------

class FornecedorCreate(BaseModel):
    nome: str = Field(min_length=2, examples=["Papelaria Central LTDA"])
    cnpj: str | None = Field(default=None, examples=["12.345.678/0001-90"])
    email: str | None = Field(default=None, examples=["contato@fornecedor.com"])
    telefone: str | None = Field(default=None, examples=["(34) 99999-0000"])


class FornecedorOut(FornecedorCreate):
    id: int


# --------------------------- Produtos ---------------------------

class ProdutoCreate(BaseModel):
    nome: str = Field(min_length=2, examples=["Caixa de papelão 40x40"])
    sku: str = Field(min_length=2, examples=["CX-PAP-40"])
    unidade: str = Field(default="un", examples=["un"])
    preco_custo: float = Field(default=0, ge=0)
    estoque_atual: int = Field(default=0, ge=0)
    estoque_minimo: int = Field(default=0, ge=0)
    fornecedor_id: int | None = None


class ProdutoUpdate(ProdutoCreate):
    """Atualização completa de um produto (mesmos campos da criação)."""


class ProdutoOut(ProdutoCreate):
    id: int
    estoque_baixo: bool = False


# ---------------------------- Pedidos ----------------------------

class PedidoCreate(BaseModel):
    produto_id: int
    fornecedor_id: int
    quantidade: int = Field(gt=0)
    preco_unitario: float = Field(ge=0)


class PedidoStatusUpdate(BaseModel):
    status: StatusPedido


class PedidoOut(BaseModel):
    id: int
    produto_id: int
    fornecedor_id: int
    quantidade: int
    preco_unitario: float
    valor_total: float
    status: StatusPedido
    data_criacao: str
    data_atualizacao: str
