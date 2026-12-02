#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
#  lotofacil.py
#
#  Copyright 2017 Marcos Aurélio Chaves
#
#  This program is free software; you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation; either version 2 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with this program; if not, write to the Free Software
#  Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston,
#  MA 02110-1301, USA.
"""Estudo estatístico da Lotofácil.

Uso:
    python3 lotofacil.py analise            # frequências, padrões e testes de aleatoriedade
    python3 lotofacil.py simular            # backtest de estratégias nos sorteios reais
    python3 lotofacil.py simular --sinteticos 100000   # idem, em sorteios aleatórios gerados
    python3 lotofacil.py esperado           # valor esperado teórico de cada tamanho de aposta

Rode `python3 lotofacil.py <comando> --help` para ver todas as opções.
"""

import argparse
import collections
import math
import random
import sys
from math import comb

DEZENAS = range(1, 26)
SORTEADAS = 15
TOTAL_COMBINACOES = comb(25, SORTEADAS)  # 3.268.760

# Partição das 25 dezenas usada nos "padrões" (9 + 5 + 11 = 25).
PRIMOS = frozenset({2, 3, 5, 7, 11, 13, 17, 19, 23})
IMPARES_NAO_PRIMOS = frozenset({1, 9, 15, 21, 25})
PARES_NAO_PRIMOS = frozenset({4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24})

# Valores APROXIMADOS -- confira os atuais no site da Caixa e ajuste pela linha
# de comando. 11, 12 e 13 acertos têm prêmio fixo; 14 e 15 são rateio (média).
PRECO_APOSTA = 3.50
PREMIOS = {11: 7.0, 12: 14.0, 13: 35.0, 14: 1500.0, 15: 1500000.0}


# ---------------------------------------------------------------------------
# Leitura dos dados
# ---------------------------------------------------------------------------

Sorteio = collections.namedtuple('Sorteio', 'concurso data dezenas')


def ler_sorteios(arq_xls):
    """Lê a planilha da Caixa. Linhas que não começam com número (cabeçalho) são ignoradas."""
    from xlrd import open_workbook  # import tardio: só é necessário para dados reais

    sheet = open_workbook(arq_xls).sheet_by_index(0)
    sorteios = []
    for i in range(sheet.nrows):
        linha = sheet.row_values(i)
        try:
            concurso = int(linha[0])
            dezenas = frozenset(int(x) for x in linha[2:2 + SORTEADAS])
        except (ValueError, TypeError):
            continue
        if len(dezenas) != SORTEADAS or not dezenas <= set(DEZENAS):
            raise ValueError('Concurso %d com dezenas inválidas: %r' % (concurso, linha[2:]))
        sorteios.append(Sorteio(concurso, str(linha[1]), dezenas))
    return sorteios


def gerar_sorteios(n, rng):
    """Sorteios puramente aleatórios, para comparação com os reais."""
    return [Sorteio(i + 1, '-', frozenset(rng.sample(DEZENAS, SORTEADAS))) for i in range(n)]


# ---------------------------------------------------------------------------
# Estatística
# ---------------------------------------------------------------------------

def padrao(dezenas):
    """(primos, ímpares não primos, pares não primos)."""
    p = len(dezenas & PRIMOS)
    i = len(dezenas & IMPARES_NAO_PRIMOS)
    return (p, i, SORTEADAS - p - i)


def fmt_padrao(pd):
    return '%dNP+%di+%dP' % pd


def prob_padrao(pd):
    """Probabilidade hipergeométrica de um padrão num sorteio aleatório."""
    p, i, q = pd
    return comb(len(PRIMOS), p) * comb(len(IMPARES_NAO_PRIMOS), i) * comb(len(PARES_NAO_PRIMOS), q) / TOTAL_COMBINACOES


def todos_padroes():
    for p in range(len(PRIMOS) + 1):
        for i in range(len(IMPARES_NAO_PRIMOS) + 1):
            q = SORTEADAS - p - i
            if 0 <= q <= len(PARES_NAO_PRIMOS):
                yield (p, i, q)


def chi2_sf(x, gl):
    """P(X >= x) para qui-quadrado com `gl` graus de liberdade (gama incompleta regularizada)."""
    a, x = gl / 2.0, x / 2.0
    if x <= 0:
        return 1.0
    lg = math.lgamma(a)
    if x < a + 1:  # série
        termo = soma = 1.0 / a
        n = a
        while abs(termo) > abs(soma) * 1e-15:
            n += 1
            termo *= x / n
            soma += termo
        return 1.0 - soma * math.exp(-x + a * math.log(x) - lg)
    # fração contínua (Lentz)
    b = x + 1 - a
    c = 1e300
    d = 1 / b
    h = d
    for k in range(1, 1000):
        an = -k * (k - a)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-15:
            break
    return h * math.exp(-x + a * math.log(x) - lg)


def teste_dezenas(sorteios):
    """Qui-quadrado da frequência das 25 dezenas.

    Cada dezena sai num concurso com prob. p = 15/25 e as contagens têm covariância
    N*0,25*(I - J/25); por isso a estatística usa N*0,25 no denominador e tem 24 g.l.
    """
    n = len(sorteios)
    freq = collections.Counter(d for s in sorteios for d in s.dezenas)
    esperado = n * SORTEADAS / 25
    escala = n * SORTEADAS * (25 - SORTEADAS) / (25 * 24)
    chi2 = sum((freq[d] - esperado) ** 2 for d in DEZENAS) / escala
    return freq, esperado, chi2, 24, chi2_sf(chi2, 24)


def teste_padroes(sorteios):
    """Qui-quadrado dos padrões; categorias com esperado < 5 são agrupadas em 'outros'."""
    n = len(sorteios)
    obs = collections.Counter(padrao(s.dezenas) for s in sorteios)
    linhas, outros_o, outros_e = [], 0, 0.0
    for pd in todos_padroes():
        e = n * prob_padrao(pd)
        if e >= 5:
            linhas.append((pd, obs[pd], e))
        else:
            outros_o += obs[pd]
            outros_e += e
    cats = [(o, e) for _, o, e in linhas] + [(outros_o, outros_e)]
    chi2 = sum((o - e) ** 2 / e for o, e in cats)
    gl = len(cats) - 1
    return obs, chi2, gl, chi2_sf(chi2, gl)


# ---------------------------------------------------------------------------
# Comando: analise
# ---------------------------------------------------------------------------

def cmd_analise(args):
    sorteios = ler_sorteios(args.arquivo)
    n = len(sorteios)
    print('Concursos lidos: %d (%s a %s)' % (n, sorteios[0].data, sorteios[-1].data))

    with open('listaDezenas.txt', 'w', encoding='utf-8') as f:
        for s in sorteios:
            f.write('%d - %s -> %s\n' % (s.concurso, s.data, ' '.join('%02d' % d for d in sorted(s.dezenas))))

    with open('listaPadroes.txt', 'w', encoding='utf-8') as f:
        for s in sorteios:
            f.write('%d - %s -> %s\n' % (s.concurso, s.data, fmt_padrao(padrao(s.dezenas))))

    freq, esperado, chi2, gl, pv = teste_dezenas(sorteios)
    with open('frequenciaDezenas.txt', 'w', encoding='utf-8') as f:
        f.write('Dezena  Observado  Esperado  Desvio\n')
        for d in DEZENAS:
            f.write('%6d  %9d  %8.1f  %+6.1f%%\n' % (d, freq[d], esperado, 100 * (freq[d] / esperado - 1)))
        f.write('\nQui-quadrado = %.2f (%d g.l.), p-valor = %.3f\n' % (chi2, gl, pv))
    print('\nFrequência das dezenas: qui-quadrado = %.2f (%d g.l.), p-valor = %.3f' % (chi2, gl, pv))

    obs, chi2, gl, pv = teste_padroes(sorteios)
    with open('frequenciaPadroes.txt', 'w', encoding='utf-8') as f:
        f.write('%-12s %9s %10s %10s\n' % ('Padrao', 'Sorteios', 'Observado', 'Teorico'))
        for pd in sorted(todos_padroes(), key=prob_padrao, reverse=True):
            if obs[pd] or prob_padrao(pd) > 1e-4:
                f.write('%-12s %9d %9.2f%% %9.2f%%\n' % (fmt_padrao(pd), obs[pd], 100 * obs[pd] / n, 100 * prob_padrao(pd)))
        f.write('\nQui-quadrado = %.2f (%d g.l.), p-valor = %.3f\n' % (chi2, gl, pv))
    print('Frequência dos padrões: qui-quadrado = %.2f (%d g.l.), p-valor = %.3f' % (chi2, gl, pv))

    print('\nInterpretação: p-valor acima de 0,05 significa que os dados são compatíveis')
    print('com sorteios puramente aleatórios -- não há viés aproveitável.')
    print('\nArquivos gerados: listaDezenas.txt, listaPadroes.txt, frequenciaDezenas.txt, frequenciaPadroes.txt')
    return 0


# ---------------------------------------------------------------------------
# Apostas e prêmios
# ---------------------------------------------------------------------------

def custo_aposta(n_dezenas, preco):
    """Uma aposta com n dezenas equivale a C(n,15) apostas simples."""
    return comb(n_dezenas, SORTEADAS) * preco


def premio_aposta(escolhidas, sorteadas, premios):
    """Prêmio total de uma aposta com 15 a 20 dezenas.

    Se a aposta contém k dezenas sorteadas, das C(n,15) combinações simples
    C(k,j)*C(n-k,15-j) acertam exatamente j. Devolve (prêmio, k).
    """
    n = len(escolhidas)
    k = len(escolhidas & sorteadas)
    total = 0.0
    for j, valor in premios.items():
        total += comb(k, j) * comb(n - k, SORTEADAS - j) * valor
    return total, k


def valor_esperado(n_dezenas, preco, premios):
    """Retorno esperado por real apostado, para uma aposta com n dezenas."""
    ganho = 0.0
    for k in range(SORTEADAS - (25 - n_dezenas), min(n_dezenas, SORTEADAS) + 1):
        if k < 0:
            continue
        p_k = comb(n_dezenas, k) * comb(25 - n_dezenas, SORTEADAS - k) / TOTAL_COMBINACOES
        ganho += p_k * sum(comb(k, j) * comb(n_dezenas - k, SORTEADAS - j) * v for j, v in premios.items())
    return ganho / custo_aposta(n_dezenas, preco)


# ---------------------------------------------------------------------------
# Estratégias: recebem o histórico ANTERIOR ao concurso e devolvem as dezenas
# ---------------------------------------------------------------------------

def _ranking(historico, janela):
    recentes = historico[-janela:]
    freq = collections.Counter(d for s in recentes for d in s.dezenas)
    return sorted(DEZENAS, key=lambda d: (freq[d], d))


def estrategia_aleatoria(historico, n, ctx):
    return frozenset(ctx['rng'].sample(DEZENAS, n))


def estrategia_quentes(historico, n, ctx):
    return frozenset(_ranking(historico, ctx['janela'])[-n:])


def estrategia_frias(historico, n, ctx):
    return frozenset(_ranking(historico, ctx['janela'])[:n])


def estrategia_atrasadas(historico, n, ctx):
    ultimo = {}
    for idx, s in enumerate(historico):
        for d in s.dezenas:
            ultimo[d] = idx
    return frozenset(sorted(DEZENAS, key=lambda d: (ultimo.get(d, -1), d))[:n])


def estrategia_repetir(historico, n, ctx):
    base = sorted(historico[-1].dezenas)
    extras = [d for d in DEZENAS if d not in historico[-1].dezenas]
    return frozenset(base + ctx['rng'].sample(extras, n - SORTEADAS))


def estrategia_padrao(historico, n, ctx):
    """15 dezenas aleatórias que seguem o padrão mais frequente até aqui."""
    alvo = collections.Counter(padrao(s.dezenas) for s in historico).most_common(1)[0][0]
    rng = ctx['rng']
    p, i, q = alvo
    base = set(rng.sample(sorted(PRIMOS), p) + rng.sample(sorted(IMPARES_NAO_PRIMOS), i)
               + rng.sample(sorted(PARES_NAO_PRIMOS), q))
    extras = [d for d in DEZENAS if d not in base]
    return frozenset(base | set(rng.sample(extras, n - SORTEADAS)))


def estrategia_fixa(historico, n, ctx):
    return ctx['fixas']


ESTRATEGIAS = collections.OrderedDict([
    ('aleatoria', (estrategia_aleatoria, 'dezenas aleatórias a cada concurso')),
    ('quentes', (estrategia_quentes, 'as mais sorteadas nos últimos N concursos')),
    ('frias', (estrategia_frias, 'as menos sorteadas nos últimos N concursos')),
    ('atrasadas', (estrategia_atrasadas, 'as que estão há mais tempo sem sair')),
    ('repetir', (estrategia_repetir, 'repete as dezenas do concurso anterior')),
    ('padrao', (estrategia_padrao, 'segue o padrão primos/ímpares/pares mais comum')),
    ('fixa', (estrategia_fixa, 'sempre as mesmas dezenas (--fixas)')),
])


# ---------------------------------------------------------------------------
# Comando: simular
# ---------------------------------------------------------------------------

def simular(sorteios, nome, n_dezenas, ctx, preco, premios, inicio):
    funcao = ESTRATEGIAS[nome][0]
    custo_unit = custo_aposta(n_dezenas, preco)
    gasto = ganho = maior = 0.0
    acertos = collections.Counter()
    saldo_min = 0.0
    for t in range(inicio, len(sorteios)):
        escolhidas = funcao(sorteios[:t], n_dezenas, ctx)
        premio, k = premio_aposta(escolhidas, sorteios[t].dezenas, premios)
        gasto += custo_unit
        ganho += premio
        maior = max(maior, premio)
        acertos[k] += 1
        saldo_min = min(saldo_min, ganho - gasto)
    return {'gasto': gasto, 'ganho': ganho, 'maior': maior, 'acertos': acertos,
            'jogos': len(sorteios) - inicio, 'saldo_min': saldo_min}


def dinheiro(v):
    s = '{:,.2f}'.format(v).replace(',', '_').replace('.', ',').replace('_', '.')
    return 'R$ ' + s


def cmd_simular(args):
    rng = random.Random(args.semente)
    premios = {11: args.premio11, 12: args.premio12, 13: args.premio13, 14: args.premio14, 15: args.premio15}
    if args.sinteticos:
        sorteios = gerar_sorteios(args.sinteticos, rng)
        origem = '%d sorteios aleatórios gerados (semente %d)' % (args.sinteticos, args.semente)
    else:
        sorteios = ler_sorteios(args.arquivo)
        origem = '%d concursos reais (%s a %s)' % (len(sorteios), sorteios[0].data, sorteios[-1].data)

    if not SORTEADAS <= args.dezenas <= 20:
        sys.exit('--dezenas deve estar entre 15 e 20')
    inicio = max(args.janela, 1)
    if inicio >= len(sorteios):
        sys.exit('Histórico insuficiente para a janela escolhida')

    ctx = {'rng': rng, 'janela': args.janela, 'fixas': None}
    nomes = args.estrategias or [e for e in ESTRATEGIAS if e != 'fixa']
    if args.fixas:
        fixas = frozenset(int(x) for x in args.fixas.replace(',', ' ').split())
        if len(fixas) != args.dezenas or not fixas <= set(DEZENAS):
            sys.exit('--fixas precisa de exatamente %d dezenas distintas entre 1 e 25' % args.dezenas)
        ctx['fixas'] = fixas
        if 'fixa' not in nomes:
            nomes.append('fixa')
    elif 'fixa' in nomes:
        sys.exit('A estratégia "fixa" exige --fixas')

    ve = valor_esperado(args.dezenas, args.preco, premios)
    print('Dados: %s' % origem)
    print('Aposta de %d dezenas = %d apostas simples = %s por concurso'
          % (args.dezenas, comb(args.dezenas, SORTEADAS), dinheiro(custo_aposta(args.dezenas, args.preco))))
    print('Cada estratégia joga uma vez em cada concurso a partir do nº %d (janela = %d).'
          % (sorteios[inicio].concurso, args.janela))
    print('Retorno teórico de QUALQUER escolha de dezenas: %.1f%% do valor apostado\n' % (100 * ve))

    cab = '%-10s %8s %16s %16s %16s %8s %16s' % ('Estrategia', 'Jogos', 'Gasto', 'Premios', 'Saldo', 'Retorno', 'Pior momento')
    print(cab)
    print('-' * len(cab))
    resultados = {}
    for nome in nomes:
        r = simular(sorteios, nome, args.dezenas, ctx, args.preco, premios, inicio)
        resultados[nome] = r
        print('%-10s %8d %16s %16s %16s %7.1f%% %16s' % (
            nome, r['jogos'], dinheiro(r['gasto']), dinheiro(r['ganho']), dinheiro(r['ganho'] - r['gasto']),
            100 * r['ganho'] / r['gasto'], dinheiro(r['saldo_min'])))

    # Distribuição de acertos (quantas das dezenas apostadas foram sorteadas)
    n = args.dezenas
    ks = range(max(0, SORTEADAS - (25 - n)), min(n, SORTEADAS) + 1)
    ks = [k for k in ks if k >= 8]
    print('\nQuantas dezenas apostadas foram sorteadas (% dos concursos) -- "teorico" = puro acaso:')
    print('%-10s' % '' + ''.join('%8d' % k for k in ks))
    jogos = len(sorteios) - inicio
    teo = [comb(n, k) * comb(25 - n, SORTEADAS - k) / TOTAL_COMBINACOES for k in ks]
    print('%-10s' % 'teorico' + ''.join('%7.2f%%' % (100 * p) for p in teo))
    for nome, r in resultados.items():
        print('%-10s' % nome + ''.join('%7.2f%%' % (100 * r['acertos'][k] / jogos) for k in ks))

    print('\nPremios usados (aproximados; ajuste com --premio11..--premio15 e --preco):')
    print('  aposta simples %s; ' % dinheiro(args.preco)
          + ', '.join('%d acertos %s' % (k, dinheiro(v)) for k, v in sorted(premios.items())))
    print('Lembrete: 14 e 15 acertos são rateio -- o valor real varia e cai quando há muitos ganhadores.')
    return 0


# ---------------------------------------------------------------------------
# Comando: esperado
# ---------------------------------------------------------------------------

def cmd_esperado(args):
    premios = {11: args.premio11, 12: args.premio12, 13: args.premio13, 14: args.premio14, 15: args.premio15}
    print('Probabilidades de uma aposta simples (15 dezenas):')
    for j in range(11, 16):
        p = comb(SORTEADAS, j) * comb(25 - SORTEADAS, SORTEADAS - j) / TOTAL_COMBINACOES
        print('  %d acertos: 1 em %s' % (j, dinheiro(1 / p)[3:]))
    print('\n%-8s %10s %16s %10s' % ('Dezenas', 'Apostas', 'Custo', 'Retorno'))
    for n in range(15, 21):
        print('%-8d %10d %16s %9.1f%%' % (n, comb(n, SORTEADAS), dinheiro(custo_aposta(n, args.preco)),
                                          100 * valor_esperado(n, args.preco, premios)))
    print('\nRetorno abaixo de 100% = em média você recebe menos do que gasta.')
    return 0


# ---------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(description='Estudo estatístico da Lotofácil')
    sub = parser.add_subparsers(dest='comando', required=True)

    def opcoes_premio(p):
        p.add_argument('--preco', type=float, default=PRECO_APOSTA, help='preço da aposta simples')
        for k in range(11, 16):
            p.add_argument('--premio%d' % k, type=float, default=PREMIOS[k], help='prêmio de %d acertos' % k)

    p = sub.add_parser('analise', help='frequências, padrões e testes de aleatoriedade')
    p.add_argument('--arquivo', default='D_LOTFAC.xls')
    p.set_defaults(func=cmd_analise)

    p = sub.add_parser('simular', help='backtest de estratégias')
    p.add_argument('--arquivo', default='D_LOTFAC.xls')
    p.add_argument('--estrategias', nargs='+', choices=list(ESTRATEGIAS),
                   help='estratégias a testar (padrão: todas exceto "fixa"). '
                   + '; '.join('%s = %s' % (k, v[1]) for k, v in ESTRATEGIAS.items()))
    p.add_argument('--dezenas', type=int, default=15, help='dezenas por aposta, de 15 a 20 (padrão 15)')
    p.add_argument('--janela', type=int, default=50, help='concursos usados por quentes/frias (padrão 50)')
    p.add_argument('--fixas', help='dezenas da estratégia "fixa", ex.: "1 2 3 ... 15"')
    p.add_argument('--sinteticos', type=int, default=0, help='usar N sorteios aleatórios em vez dos reais')
    p.add_argument('--semente', type=int, default=2017, help='semente do gerador aleatório')
    opcoes_premio(p)
    p.set_defaults(func=cmd_simular)

    p = sub.add_parser('esperado', help='valor esperado teórico por tamanho de aposta')
    opcoes_premio(p)
    p.set_defaults(func=cmd_esperado)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
