import random
from pathlib import Path


def calcular_ganho_marginal(candidato, pontos_cobertos_por_local, demanda_coberta, cobertura):
    #Calcula o ganho marginal de um candidato no MCLP.
    ganho = 0

    for ponto in pontos_cobertos_por_local[candidato]:
        if ponto not in demanda_coberta:
            ganho += cobertura.get(ponto, 1)

    return ganho


def construir_lrc(ganhos, alpha):
    melhor_ganho = max(ganhos.values())
    pior_ganho = min(ganhos.values())

    limite = melhor_ganho - alpha * (melhor_ganho - pior_ganho)

    lrc = [
        candidato
        for candidato, ganho in ganhos.items()
        if ganho >= limite
    ]

    if not lrc:
        lrc = [max(ganhos, key=ganhos.get)]

    return lrc


def calcular_demanda_coberta(solucao, pontos_cobertos_por_local):
    demanda_coberta = set()

    for local in solucao:
        demanda_coberta.update(pontos_cobertos_por_local[local])

    return demanda_coberta


def calcular_valor_total(demanda_coberta, cobertura):
    return sum(cobertura.get(ponto, 1) for ponto in demanda_coberta)


def construcao_mclp(locais_candidatos, pontos_cobertos_por_local, cobertura, p, alpha):
    if not 0 <= alpha <= 1:
        raise ValueError("alpha deve estar entre 0 e 1.")

    solucao = []
    demanda_coberta = set()
    candidatos_disponiveis = set(locais_candidatos)

    while len(solucao) < p and candidatos_disponiveis:
        ganhos = {}

        for candidato in candidatos_disponiveis:
            ganhos[candidato] = calcular_ganho_marginal(
                candidato,
                pontos_cobertos_por_local,
                demanda_coberta,
                cobertura,
            )

        if max(ganhos.values()) == 0:
            break

        lrc = construir_lrc(ganhos, alpha)
        escolhido = random.choice(lrc)

        solucao.append(escolhido)
        candidatos_disponiveis.remove(escolhido)
        demanda_coberta.update(pontos_cobertos_por_local[escolhido])

    valor_total = calcular_valor_total(demanda_coberta, cobertura)
    return solucao, demanda_coberta, valor_total


def busca_local(solucao, locais_candidatos, pontos_cobertos_por_local, cobertura):

    solucao_atual = list(solucao)
    demanda_atual = calcular_demanda_coberta(solucao_atual, pontos_cobertos_por_local)
    valor_atual = calcular_valor_total(demanda_atual, cobertura)

    melhorou = True

    while melhorou:
        melhorou = False
        melhor_solucao = solucao_atual
        melhor_demanda = demanda_atual
        melhor_valor = valor_atual

        candidatos_fora = [local for local in locais_candidatos if local not in solucao_atual]

        for local_saida in solucao_atual:
            for local_entrada in candidatos_fora:
                nova_solucao = [local for local in solucao_atual if local != local_saida]
                nova_solucao.append(local_entrada)

                nova_demanda = calcular_demanda_coberta(nova_solucao, pontos_cobertos_por_local)
                novo_valor = calcular_valor_total(nova_demanda, cobertura)

                if novo_valor > melhor_valor:
                    melhor_solucao = nova_solucao
                    melhor_demanda = nova_demanda
                    melhor_valor = novo_valor
                    melhorou = True

        solucao_atual = melhor_solucao
        demanda_atual = melhor_demanda
        valor_atual = melhor_valor

    return solucao_atual, demanda_atual, valor_atual


def grasp_completo(locais_candidatos, pontos_cobertos_por_local, cobertura, p, alpha, num_iteracoes):
    melhor_solucao_global = None
    melhor_demanda_global = None
    melhor_valor_global = 0
    
    for iteracao in range(num_iteracoes):
        # Fase de construção
        S, demanda, valor = construcao_mclp(
            locais_candidatos,
            pontos_cobertos_por_local,
            cobertura,
            p,
            alpha
        )
        
        # Fase de busca local
        S, demanda, valor = busca_local(
            S,
            locais_candidatos,
            pontos_cobertos_por_local,
            cobertura
        )
        
        # Atualiza melhor solução global
        if valor > melhor_valor_global:
            melhor_valor_global = valor
            melhor_solucao_global = S
            melhor_demanda_global = demanda
        
        print(f"Iteração {iteracao + 1}: Valor = {valor}")
    
    return melhor_solucao_global, melhor_demanda_global, melhor_valor_global


def carregar_locais(caminho_arquivo):
    with open(caminho_arquivo, "r", encoding="utf-8") as arquivo:
        return [linha.strip() for linha in arquivo if linha.strip()]


def carregar_pontos_cobertos_por_local(caminho_arquivo):
    pontos_cobertos_por_local = {}

    with open(caminho_arquivo, "r", encoding="utf-8") as arquivo:
        for linha in arquivo:
            linha = linha.strip()
            if not linha or linha.startswith("#"):
                continue

            local, pontos_texto = linha.split(":", 1)
            pontos = {
                int(ponto.strip())
                for ponto in pontos_texto.split(",")
                if ponto.strip()
            }
            pontos_cobertos_por_local[local.strip()] = pontos

    return pontos_cobertos_por_local


def carregar_cobertura(caminho_arquivo):
    cobertura = {}

    with open(caminho_arquivo, "r", encoding="utf-8") as arquivo:
        for linha in arquivo:
            linha = linha.strip()
            if not linha or linha.startswith("#"):
                continue

            ponto, valor = linha.split(":", 1)
            cobertura[int(ponto.strip())] = float(valor.strip())

    return cobertura


def carregar_dados(base_dir):
    locais = carregar_locais(base_dir / "locais.txt")
    pontos_cobertos_por_local = carregar_pontos_cobertos_por_local(base_dir / "pontos_por_local.txt")
    cobertura = carregar_cobertura(base_dir / "cobertura.txt")

    return locais, pontos_cobertos_por_local, cobertura


base_dir = Path(__file__).resolve().parent / "dados"
locais_candidatos, pontos_cobertos_por_local, cobertura = carregar_dados(base_dir)

p = int(input("Qual o total 'p' de facilidades que podem ser instaladas? \n"))
alpha = float(input("Qual o percentual de aleatoriedade? (Entre 0 e 1) \n"))
num_iteracoes = int(input("Quantas iterações do GRASP deseja executar? \n"))

S, demanda_coberta, valor_total = grasp_completo(
    locais_candidatos,
    pontos_cobertos_por_local,
    cobertura,
    p,
    alpha,
    num_iteracoes
)

print("Solução construída:", S)
print("Demanda coberta:", demanda_coberta)
print("Valor total coberto (Função Objetivo):", valor_total)