"""Corre as perguntas de teste e escreve relatorio_teste.md.

    python testar.py            so a pesquisa nos guias
    python testar.py --ia       pesquisa + resposta da IA (llama-server ligado)
"""
import json
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / "servidor"))
from guias import Biblioteca  # noqa: E402
import ia  # noqa: E402

config = json.loads((AQUI / "servidor" / "config.json").read_text(encoding="utf-8"))
biblioteca = Biblioteca(AQUI / "guias")
com_ia = "--ia" in sys.argv
if com_ia and not ia.ia_disponivel(config["llama_url"]):
    sys.exit("A IA não está ligada em %s. Corre primeiro iniciar-ia.bat." % config["llama_url"])

linhas = ["# Relatório de teste", ""]
certas = total = 0
for linha in (AQUI / "perguntas_teste.txt").read_text(encoding="utf-8").splitlines():
    if not linha.strip() or linha.startswith("#"):
        continue
    pergunta, esperado = [p.strip() for p in linha.split("|")]
    aceites = [g.strip() for g in esperado.split(",")]
    total += 1
    excertos = biblioteca.pesquisar(pergunta, config["max_excertos"])
    primeiro = excertos[0]["guia"] if excertos else "(nada)"
    ok = primeiro in aceites
    certas += ok
    print("%s  %s  -> %s" % ("OK  " if ok else "FALHA", pergunta, primeiro))
    linhas += ["## %s" % pergunta, "",
               "- Guia esperado: `%s`; encontrado em primeiro: `%s` (%s)" % (
                   esperado, primeiro, "certo" if ok else "ERRADO")]
    if com_ia:
        inicio = time.time()
        modo, usados = ia.escolher(config["llama_url"], biblioteca, pergunta, config["max_excertos"])
        resposta = "".join(ia.responder(config["llama_url"], pergunta, usados,
                                        config["max_tokens"], config["temperatura"]))
        segundos = time.time() - inicio
        palavras = len(resposta.split())
        linhas += ["- Modo: %s. Tempo: %.0f s, %d palavras (%.1f palavras por segundo)" % (
            modo, segundos, palavras, palavras / max(segundos, 0.1)), "", resposta.strip()]
    linhas.append("")

resumo = "Pesquisa certa em %d de %d perguntas." % (certas, total)
linhas.insert(2, resumo + "\n")
(AQUI / "relatorio_teste.md").write_text("\n".join(linhas), encoding="utf-8")
print("\n" + resumo + " Relatório em relatorio_teste.md")
