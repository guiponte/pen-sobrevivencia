"""Servidor da pen de sobrevivencia (fase 1: tudo no PC).

Correr:  python servidor/app.py      e abrir  http://localhost:8000

So usa a biblioteca padrao do Python (3.9 ou mais recente).
"""
import json
import mimetypes
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))

from guias import Biblioteca  # noqa: E402
from mapas import Mapas  # noqa: E402
import ia  # noqa: E402

CONFIG = json.loads((AQUI / "config.json").read_text(encoding="utf-8"))
PASTA_WEB = RAIZ / "web"
PASTA_MAPA = RAIZ / "mapa"
MAPAS = Mapas(PASTA_MAPA)
BIBLIOTECA = Biblioteca(RAIZ / "guias")

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/x-protobuf", ".pbf")
mimetypes.add_type("application/octet-stream", ".pmtiles")


def dentro_de(base, relativo):
    """Caminho dentro de 'base', ou None se tentar sair dela."""
    alvo = (base / relativo).resolve()
    try:
        alvo.relative_to(base.resolve())
    except ValueError:
        return None
    return alvo


class Pedido(BaseHTTPRequestHandler):
    server_version = "PenSobrevivencia/0.1"

    def log_message(self, formato, *args):
        # so mostra na consola os pedidos a API, nao cada ficheiro
        if args and "/api/" in str(args[0]):
            super().log_message(formato, *args)

    # ---------- respostas ----------
    def enviar_json(self, dados, codigo=200):
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def enviar_ficheiro(self, caminho):
        tamanho = caminho.stat().st_size
        tipo = mimetypes.guess_type(caminho.name)[0] or "application/octet-stream"
        if tipo.startswith("text/") or tipo == "application/javascript":
            tipo += "; charset=utf-8"
        inicio, fim, codigo = 0, tamanho - 1, 200
        intervalo = self.headers.get("Range")
        if intervalo and intervalo.startswith("bytes="):
            # o mapa (PMTiles) e lido aos bocados com pedidos Range
            try:
                a, b = intervalo[6:].split(",")[0].split("-")
                if a == "":
                    inicio = max(0, tamanho - int(b))
                else:
                    inicio = int(a)
                    fim = min(int(b), tamanho - 1) if b else tamanho - 1
                if inicio > fim or inicio >= tamanho:
                    raise ValueError
                codigo = 206
            except ValueError:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % tamanho)
                self.end_headers()
                return
        comprimento = fim - inicio + 1
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(comprimento))
        self.send_header("Accept-Ranges", "bytes")
        if codigo == 206:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (inicio, fim, tamanho))
        self.end_headers()
        if self.command == "HEAD":
            return
        with open(caminho, "rb") as f:
            f.seek(inicio)
            falta = comprimento
            while falta > 0:
                bloco = f.read(min(65536, falta))
                if not bloco:
                    break
                self.wfile.write(bloco)
                falta -= len(bloco)

    # ---------- rotas ----------
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        url = urlparse(self.path)
        caminho = unquote(url.path)
        params = parse_qs(url.query)

        if caminho == "/api/estado":
            return self.enviar_json({
                "ia": ia.ia_disponivel(CONFIG["llama_url"]),
                "guias": len(BIBLIOTECA.guias),
                "excertos": len(BIBLIOTECA.excertos),
                "mapa": bool(MAPAS.instalados()),
            })
        if caminho == "/api/guias":
            return self.enviar_json(BIBLIOTECA.lista())
        if caminho == "/api/guia":
            guia = BIBLIOTECA.guias.get(params.get("id", [""])[0])
            if not guia:
                return self.enviar_json({"erro": "guia não encontrado"}, 404)
            return self.enviar_json(guia)
        if caminho == "/api/pesquisar":
            pergunta = params.get("q", [""])[0]
            return self.enviar_json(BIBLIOTECA.pesquisar(pergunta, CONFIG["max_excertos"]))
        if caminho == "/api/mapas":
            return self.enviar_json(MAPAS.resumo())
        if caminho == "/api/mapas/estado":
            return self.enviar_json(MAPAS.estado())
        if caminho == "/api/mapas/estimar":
            try:
                mb = MAPAS.estimar(params.get("pais", [""])[0], params.get("detalhe", [""])[0])
                return self.enviar_json({"mb": mb})
            except Exception as erro:
                return self.enviar_json({"erro": str(erro)}, 400)
        if caminho == "/api/recarregar":
            BIBLIOTECA.carregar()
            return self.enviar_json({"guias": len(BIBLIOTECA.guias)})
        if caminho.startswith("/api/"):
            return self.enviar_json({"erro": "rota desconhecida"}, 404)

        if caminho.startswith("/mapa/"):
            alvo = dentro_de(PASTA_MAPA, caminho[len("/mapa/"):])
        else:
            alvo = dentro_de(PASTA_WEB, caminho.lstrip("/") or "index.html")
        if alvo and alvo.is_file():
            return self.enviar_ficheiro(alvo)
        if caminho.startswith("/fontes/") and caminho.endswith(".pbf"):
            # letras de alfabetos que nao guardamos: resposta vazia em vez de erro
            self.send_response(200)
            self.send_header("Content-Type", "application/x-protobuf")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_error(404, "Nao encontrado")

    def do_POST(self):
        rota = urlparse(self.path).path
        try:
            tamanho = int(self.headers.get("Content-Length", "0"))
            dados = json.loads(self.rfile.read(tamanho) or b"{}")
            if not isinstance(dados, dict):
                dados = {}
        except ValueError:
            dados = {}
        if rota == "/api/mapas/transferir":
            try:
                MAPAS.transferir(str(dados.get("pais", "")), str(dados.get("detalhe", "")))
                return self.enviar_json({"ok": True})
            except Exception as erro:
                return self.enviar_json({"erro": str(erro)}, 400)
        if rota != "/api/perguntar":
            return self.enviar_json({"erro": "rota desconhecida"}, 404)
        pergunta = str(dados.get("pergunta", "")).strip()
        # ultimas trocas da conversa, enviadas pela pagina
        historico = []
        for troca in (dados.get("historico") or [])[-3:]:
            if isinstance(troca, dict) and troca.get("p") and troca.get("r"):
                historico.append({"p": str(troca["p"])[:600], "r": str(troca["r"])[:1500]})
        anterior = historico[-1]["p"] if historico else ""
        if not pergunta:
            return self.enviar_json({"erro": "pergunta vazia"}, 400)

        excertos = BIBLIOTECA.contexto(pergunta, CONFIG["max_excertos"])
        # "fraca": o melhor guia tem menos de 30 % das palavras da pergunta
        fraca = bool(excertos) and BIBLIOTECA.cobertura(pergunta, excertos[0]["guia"]) < 0.3
        # resposta em linhas JSON, enviadas a medida que ficam prontas
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()

        def linha(dados):
            self.wfile.write((json.dumps(dados, ensure_ascii=False) + "\n").encode("utf-8"))
            self.wfile.flush()

        try:
            linha({"tipo": "fontes", "fontes": excertos, "fraca": fraca})
            if not ia.ia_disponivel(CONFIG["llama_url"]):
                # sem IA: mostra os excertos mais proximos, por ordem de relevancia
                linha({"tipo": "sem_ia", "excertos": BIBLIOTECA.pesquisar(pergunta, 2 if fraca else 3)})
                return
            modo, usados = ia.escolher(CONFIG["llama_url"], BIBLIOTECA, pergunta,
                                       CONFIG["max_excertos"], anterior)
            linha({"tipo": "modo", "modo": modo, "fontes": usados})
            for texto in ia.responder(CONFIG["llama_url"], pergunta, usados,
                                      CONFIG["max_tokens"], CONFIG["temperatura"], historico):
                linha({"tipo": "texto", "t": texto})
            linha({"tipo": "fim"})
        except (BrokenPipeError, ConnectionResetError):
            pass  # o utilizador fechou a pagina a meio
        except Exception as erro:  # a IA falhou a meio: avisa a pagina
            try:
                linha({"tipo": "erro", "mensagem": str(erro)})
            except OSError:
                pass


def main():
    endereco = (CONFIG.get("anfitriao", "127.0.0.1"), int(CONFIG.get("porta", 8000)))
    servidor = ThreadingHTTPServer(endereco, Pedido)
    servidor.daemon_threads = True
    print("Pen de Sobrevivência — fase 1")
    print("  Guias carregados: %d (%d excertos)" % (len(BIBLIOTECA.guias), len(BIBLIOTECA.excertos)))
    print("  Pesquisa: %s" % ("SQLite FTS5" if BIBLIOTECA.bd is not None else "simples (sem FTS5)"))
    print("  IA (llama-server): %s" % ("ligada" if ia.ia_disponivel(CONFIG["llama_url"]) else "desligada"))
    nomes = ", ".join(m["nome"] for m in MAPAS.instalados())
    print("  Mapas: %s" % (nomes or "nenhum (escolhe o país no separador Mapa)"))
    print("  Abrir no browser: http://localhost:%d" % endereco[1])
    print("  Ctrl+C para parar.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor parado.")


if __name__ == "__main__":
    main()
