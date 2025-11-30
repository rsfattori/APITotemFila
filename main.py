from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from fastapi.security import HTTPBearer
import uvicorn


class Cliente(BaseModel):
    posicao: int
    nome: str = Field(..., max_length=20)
    data_chegada: datetime
    tipo_atendimento: str  # N ou P
    atendido: bool = False

class ClienteRequest(BaseModel):
    nome: str = Field(..., max_length=20)
    tipo_atendimento: str = Field(..., pattern="^[NP]$")


app = FastAPI(title="API Fila de Atendimento")


fila: List[dict] = []  # armazena em memoria


@app.get("/fila", response_model=List[dict]) 
async def listar_fila():
  
    nao_atendidos = [cliente for cliente in fila if not cliente["atendido"]] # cria os usuarios nao atendidos
    return nao_atendidos

@app.get("/fila/{id}", response_model=dict)
async def obter_cliente(id: int):
 
    if id < 1 or id > len(fila):      #pega um cliente pela posicao
        raise HTTPException(status_code=404, detail="Cliente não encontrado na posição informada")
    
    cliente = fila[id-1]  
    if cliente["atendido"]:
        raise HTTPException(status_code=404, detail="Cliente não encontrado na posição informada")
    
    return cliente

@app.post("/fila")
async def adicionar_cliente(cliente: ClienteRequest):
    
    nova_posicao = len([c for c in fila if not c["atendido"]]) + 1  #aciciona um cliente, clientes prioritários vem primeiro
    
    novo_cliente = {
        "posicao": nova_posicao,
        "nome": cliente.nome,
        "data_chegada": datetime.now(),
        "tipo_atendimento": cliente.tipo_atendimento,
        "atendido": False
    }
    
    fila.append(novo_cliente)

    reajustar_posicoes() #reajusta a posicao após o atendimento
    
    return {"mensagem": "Cliente adicionado com sucesso", "cliente": novo_cliente}

@app.put("/fila")
async def avancar_fila():
    
    nao_atendidos = [c for c in fila if not c["atendido"]] #reajusta a fila ( o cliente com valor 1 é o atendido)
    
    if not nao_atendidos:
        return {"mensagem": "Fila vazia"}
    
 
    cliente_atendido = nao_atendidos[0] #cliente na posicao 1 é atendido
    cliente_atendido["atendido"] = True
    cliente_atendido["posicao"] = 0
    
    
    for i in range(1, len(nao_atendidos)):  #outros clientes avançam
        nao_atendidos[i]["posicao"] -= 1
    
    reajustar_posicoes()
    return {"mensagem": "Fila avançada com sucesso"}

@app.delete("/fila/{id}")
async def remover_cliente(id: int): #remove cliente
  
    if id < 1 or id > len(fila):
        raise HTTPException(status_code=404, detail="Cliente não encontrado na posição informada")
    
    cliente_remover = fila[id-1]
    if cliente_remover["atendido"]:
        raise HTTPException(status_code=404, detail="Cliente não encontrado na posição informada")
    

    fila.pop(id-1)
    reajustar_posicoes()
    
    return {"mensagem": "Cliente removido com sucesso"}

def reajustar_posicoes():
    nao_atendidos = [c for c in fila if not c["atendido"]]
    for i, cliente in enumerate(nao_atendidos, 1):
        cliente["posicao"] = i

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
