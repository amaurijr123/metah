import random
from pathlib import Path


def calcular_ganho_marginal(candidato, pontos_cobertos_por_local, demanda_coberta, cobertura):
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


def busca_tabu(
    solucao_inicial,
    locais_candidatos,
    pontos_cobertos_por_local,
    cobertura,
    max_iteracoes,
    tenure,
):
    solucao_atual = list(solucao_inicial)
    demanda_atual = calcular_demanda_coberta(solucao_atual, pontos_cobertos_por_local)
    valor_atual = calcular_valor_total(demanda_atual, cobertura)

    melhor_solucao = list(solucao_atual)
    melhor_demanda = set(demanda_atual)
    melhor_valor = valor_atual

    tabu_list = {}

    for iteracao in range(max_iteracoes):
        melhor_movimento = None
        melhor_movimento_valor = -1
        melhor_movimento_solucao = None
        melhor_movimento_demanda = None

        candidatos_fora = [local for local in locais_candidatos if local not in solucao_atual]

        for local_saida in solucao_atual:
            for local_entrada in candidatos_fora:
                move = (local_saida, local_entrada)
                proibido = move in tabu_list and tabu_list[move] > iteracao

                nova_solucao = [local for local in solucao_atual if local != local_saida]
                nova_solucao.append(local_entrada)

                nova_demanda = calcular_demanda_coberta(nova_solucao, pontos_cobertos_por_local)
                novo_valor = calcular_valor_total(nova_demanda, cobertura)

                if proibido and novo_valor <= melhor_valor:
                    continue

                if novo_valor > melhor_movimento_valor:
                    melhor_movimento = move
                    melhor_movimento_valor = novo_valor
                    melhor_movimento_solucao = nova_solucao
                    melhor_movimento_demanda = nova_demanda

        if melhor_movimento is None:
            break

        solucao_atual = melhor_movimento_solucao
        demanda_atual = melhor_movimento_demanda
        valor_atual = melhor_movimento_valor

        tabu_list[(melhor_movimento[1], melhor_movimento[0])] = iteracao + tenure

        tabu_list = {
            movimento: expiracao
            for movimento, expiracao in tabu_list.items()
            if expiracao > iteracao
        }

        if valor_atual > melhor_valor:
            melhor_solucao = list(solucao_atual)
            melhor_demanda = set(demanda_atual)
            melhor_valor = valor_atual

        print(f"Iteração {iteracao + 1}: Valor atual = {valor_atual}, melhor valor = {melhor_valor}")

    return melhor_solucao, melhor_demanda, melhor_valor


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
alpha = float(input("Qual o percentual de aleatoriedade da construção? (Entre 0 e 1) \n"))
max_iteracoes = int(input("Quantas iterações da busca tabu deseja executar? \n"))
tenure = int(input("Qual o tenure tabu deseja usar? \n"))

solucao_inicial, demanda_inicial, valor_inicial = construcao_mclp(
    locais_candidatos,
    pontos_cobertos_por_local,
    cobertura,
    p,
    alpha,
)

solucao_final, demanda_final, valor_final = busca_tabu(
    solucao_inicial,
    locais_candidatos,
    pontos_cobertos_por_local,
    cobertura,
    max_iteracoes,
    tenure,
)

print("Solução inicial:", solucao_inicial)
print("Demanda inicial:", demanda_inicial)
print("Valor inicial:", valor_inicial)
print("Solução final:", solucao_final)
print("Demanda final:", demanda_final)
print("Valor final:", valor_final)
