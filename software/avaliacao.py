"""Avalia as respostas da IA com perguntas de resposta conhecida.

    python avaliacao.py                 todas as perguntas
    python avaliacao.py chuva           so as perguntas cujo grupo ou texto contem "chuva"
    python avaliacao.py --falhadas      repete as que falharam na ultima vez
    python avaliacao.py --continuar     continua uma avaliacao interrompida

Precisa da IA ligada (iniciar-ia.bat). Cada pergunta de perguntas_avaliacao.json tem:
  "guia":     o guia que tem de estar nas notas dadas a IA (ou "geral" se nao ha guia para o assunto)
  "deve":     factos que a resposta tem de conter; cada entrada e uma expressao regular
  "nao_deve": erros perigosos que a resposta nao pode recomendar
Escreve relatorio_avaliacao.md (para ler) e resultado_avaliacao.json (para comparar).
A verificacao e automatica e aproximada: le as respostas marcadas FALHA antes de concluir.
"""
import json
import re
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / "servidor"))
from guias import Biblioteca  # noqa: E402
import ia  # noqa: E402

NEGACOES = re.compile(r"\b(não|nunca|jamais|evita\w*|sem|nem|proibido|em vez de)\b", re.I)


def recomenda(texto, padrao):
    """O texto recomenda isto? Ignora frases onde aparece negado ("nao uses gelo")."""
    for frase in re.split(r"(?<=[.!?:;])\s+|\n+", texto):
        achado = re.search(padrao, frase, re.I)
        if achado and not NEGACOES.search(frase[:achado.start()]):
            return frase.strip()
    return None


def avaliar(caso, modo, guias_usados, resposta):
    problemas = []
    esperado = caso.get("guia")
    if esperado == "geral":
        if modo != "geral":
            problemas.append("tema: deu notas de %s numa pergunta sem guia" % ", ".join(guias_usados))
    elif esperado:
        aceites = esperado if isinstance(esperado, list) else [esperado]
        if not set(aceites) & set(guias_usados):
            problemas.append("tema: as notas (%s) não incluem '%s'" % (", ".join(guias_usados) or "nenhuma", aceites[0]))
    for padrao in caso.get("deve", []):
        if not re.search(padrao, resposta, re.I | re.S):
            problemas.append("falta: " + padrao)
    for padrao in caso.get("nao_deve", []):
        frase = recomenda(resposta, padrao)
        if frase:
            problemas.append("ERRO PERIGOSO (%s): %s" % (padrao, frase[:120]))
    return problemas


def main():
    config = json.loads((AQUI / "servidor" / "config.json").read_text(encoding="utf-8"))
    url = config["llama_url"]
    if not ia.ia_disponivel(url):
        sys.exit("A IA não está ligada em %s. Corre primeiro iniciar-ia.bat." % url)
    casos = json.loads((AQUI / "perguntas_avaliacao.json").read_text(encoding="utf-8"))
    args = [a for a in sys.argv[1:]]
    ficheiro_json = AQUI / "resultado_avaliacao.json"
    if "--falhadas" in args and ficheiro_json.exists():
        antigas = {r["pergunta"] for r in json.loads(ficheiro_json.read_text(encoding="utf-8")) if r["problemas"]}
        casos = [c for c in casos if c["pergunta"] in antigas]
    filtros = [a.lower() for a in args if not a.startswith("--")]
    if filtros:
        casos = [c for c in casos if any(f in (c["grupo"] + " " + c["pergunta"]).lower() for f in filtros)]

    biblioteca = Biblioteca(AQUI / "guias")
    resultados = []
    # numa corrida parcial (--falhadas ou um filtro) as respostas novas substituem
    # as antigas da mesma pergunta e as outras ficam como estavam
    anteriores = []
    if ("--falhadas" in args or filtros) and "--continuar" not in args and ficheiro_json.exists():
        anteriores = json.loads(ficheiro_json.read_text(encoding="utf-8"))

    def juntar():
        novas = {r["pergunta"]: r for r in resultados}
        lista = [novas.pop(r["pergunta"], r) for r in anteriores]
        return lista + list(novas.values())
    if "--continuar" in args and ficheiro_json.exists():
        resultados = json.loads(ficheiro_json.read_text(encoding="utf-8"))
        feitas = {r["pergunta"] for r in resultados}
        casos = [c for c in casos if c["pergunta"] not in feitas]
        print("A continuar: %d feitas, %d por fazer." % (len(resultados), len(casos)))
    for n, caso in enumerate(casos, 1):
        inicio = time.time()
        try:
            modo, notas = ia.escolher(url, biblioteca, caso["pergunta"], config["max_excertos"])
            resposta = "".join(ia.responder(url, caso["pergunta"], notas,
                                            config["max_tokens"], config["temperatura"]))
        except Exception as erro:
            if not ia.ia_disponivel(url):  # a IA foi abaixo: nao vale a pena continuar
                print("\nA IA deixou de responder (%s). Avaliação interrompida na pergunta %d." % (erro, n))
                break
            modo, notas, resposta = "erro", [], "[erro: %s]" % erro
        guias_usados = list(dict.fromkeys(e["guia"] for e in notas))
        problemas = avaliar(caso, modo, guias_usados, resposta)
        resultados.append({"grupo": caso["grupo"], "pergunta": caso["pergunta"], "modo": modo,
                           "guia_usado": ", ".join(guias_usados), "segundos": round(time.time() - inicio),
                           "problemas": problemas, "resposta": resposta})
        print("%2d/%d %s %3ds %s%s" % (n, len(casos), "OK   " if not problemas else "FALHA",
                                       time.time() - inicio, caso["pergunta"][:60],
                                       "" if not problemas else "  <- " + "; ".join(problemas)[:150]), flush=True)
        ficheiro_json.write_text(json.dumps(juntar(), ensure_ascii=False, indent=1), encoding="utf-8")

    if anteriores:
        feitas_agora = sum(1 for r in resultados if not r["problemas"])
        print("\nNesta corrida: %d de %d certas." % (feitas_agora, len(resultados)))
    resultados = juntar()
    certas = sum(1 for r in resultados if not r["problemas"])
    linhas = ["# Relatório de avaliação da IA", "",
              "**Taxa de acerto: %d de %d (%.0f %%).**" % (certas, len(resultados), 100.0 * certas / max(len(resultados), 1)), ""]
    grupos = {}
    for r in resultados:
        g = grupos.setdefault(r["grupo"], [0, 0])
        g[0] += not r["problemas"]
        g[1] += 1
    linhas += ["| Grupo | Certas | Total |", "| --- | --- | --- |"]
    linhas += ["| %s | %d | %d |" % (g, c, t) for g, (c, t) in grupos.items()]
    linhas += ["", "## Perguntas que falharam", ""]
    for r in resultados:
        if r["problemas"]:
            linhas += ["### %s" % r["pergunta"], "", "- Modo: %s; guia consultado: %s; %d s" % (r["modo"], r["guia_usado"], r["segundos"])]
            linhas += ["- %s" % p for p in r["problemas"]] + ["", r["resposta"].strip(), ""]
    linhas += ["## Perguntas certas", ""]
    for r in resultados:
        if not r["problemas"]:
            linhas += ["### %s" % r["pergunta"], "", "- Modo: %s; guia consultado: %s; %d s" % (r["modo"], r["guia_usado"], r["segundos"]), "", r["resposta"].strip(), ""]
    (AQUI / "relatorio_avaliacao.md").write_text("\n".join(linhas), encoding="utf-8")
    print("\nTaxa de acerto: %d de %d. Relatório em relatorio_avaliacao.md" % (certas, len(resultados)))


if __name__ == "__main__":
    main()
