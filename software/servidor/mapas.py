"""Mapas offline por pais.

O utilizador escolhe o pais e o nivel de detalhe; o servidor recorta essa
zona do mapa mundial do Protomaps (precisa de internet, uma so vez) e guarda
o resultado em mapa/<pais>.pmtiles. Usa a ferramenta "pmtiles" (go-pmtiles).
"""
import datetime
import os
import re
import shutil
import subprocess
import threading
import urllib.error
import urllib.request
from pathlib import Path

ORIGEM = "https://build.protomaps.com/%s.pmtiles"

# Retangulos aproximados: oeste, sul, leste, norte
PAISES = {
    "portugal": ("Portugal continental", (-9.6, 36.8, -6.1, 42.2)),
    "acores": ("Açores", (-31.4, 36.8, -24.9, 39.8)),
    "madeira": ("Madeira", (-17.4, 32.3, -16.2, 33.2)),
    "espanha": ("Espanha e Baleares", (-9.4, 35.9, 4.4, 43.9)),
    "canarias": ("Canárias", (-18.3, 27.5, -13.3, 29.5)),
    "franca": ("França", (-5.3, 41.3, 9.7, 51.2)),
    "reino-unido": ("Reino Unido", (-8.7, 49.8, 1.9, 60.9)),
    "irlanda": ("Irlanda", (-10.7, 51.3, -5.9, 55.5)),
    "alemanha": ("Alemanha", (5.8, 47.2, 15.1, 55.1)),
    "italia": ("Itália", (6.6, 35.4, 18.6, 47.1)),
    "suica": ("Suíça", (5.9, 45.8, 10.5, 47.9)),
    "belgica": ("Bélgica", (2.5, 49.4, 6.5, 51.6)),
    "paises-baixos": ("Países Baixos", (3.3, 50.7, 7.3, 53.6)),
    "luxemburgo": ("Luxemburgo", (5.7, 49.4, 6.6, 50.2)),
    "brasil": ("Brasil", (-74.1, -33.8, -34.7, 5.3)),
    "angola": ("Angola", (11.6, -18.1, 24.1, -4.3)),
    "mocambique": ("Moçambique", (30.2, -26.9, 40.9, -10.4)),
    "cabo-verde": ("Cabo Verde", (-25.4, 14.8, -22.6, 17.3)),
}

# nivel de zoom maximo guardado
DETALHES = {
    "leve": ("Leve: cidades e estradas principais", 11),
    "medio": ("Médio: todas as estradas e localidades", 13),
    "completo": ("Completo: ruas, caminhos e edifícios", 15),
}

SEM_JANELA = 0x08000000 if os.name == "nt" else 0


class Mapas:
    def __init__(self, pasta):
        self.pasta = Path(pasta)
        self.pasta.mkdir(exist_ok=True)
        self._versao = None
        self._tranca = threading.Lock()
        self.transferencia = {"ativa": False, "pais": None, "mb": 0, "total_mb": 0,
                              "erro": None, "concluida": None}

    # ---------- o que existe ----------
    def ferramenta(self):
        local = self.pasta / ("pmtiles.exe" if os.name == "nt" else "pmtiles")
        if local.is_file():
            return str(local)
        return shutil.which("pmtiles")

    def instalados(self):
        lista = []
        for f in sorted(self.pasta.glob("*.pmtiles")):
            nome, caixa = PAISES.get(f.stem, (f.stem, None))
            lista.append({"id": f.stem, "nome": nome, "caixa": caixa,
                          "mb": round(f.stat().st_size / 1e6)})
        return lista

    def resumo(self):
        return {
            "instalados": self.instalados(),
            "paises": [{"id": k, "nome": v[0]} for k, v in PAISES.items()],
            "detalhes": [{"id": k, "nome": v[0]} for k, v in DETALHES.items()],
            "ferramenta": bool(self.ferramenta()),
            "transferencia": self.estado(),
        }

    # ---------- mapa mundial de origem ----------
    def versao(self):
        """Data (AAAAMMDD) do mapa mundial mais recente publicado."""
        if self._versao:
            return self._versao
        hoje = datetime.date.today()
        for dias in range(0, 21):
            data = (hoje - datetime.timedelta(days=dias)).strftime("%Y%m%d")
            # sem este cabecalho o servidor recusa o pedido (erro 403)
            pedido = urllib.request.Request(ORIGEM % data, method="HEAD",
                                            headers={"User-Agent": "PenSobrevivencia/0.1"})
            try:
                with urllib.request.urlopen(pedido, timeout=8) as r:
                    if r.status == 200:
                        self._versao = data
                        return data
            except (urllib.error.URLError, OSError):
                continue
        raise RuntimeError("Não consegui chegar ao mapa mundial. Há ligação à internet?")

    def _comando(self, pais, detalhe, destino, ensaio=False):
        caixa = PAISES[pais][1]
        comando = [self.ferramenta(), "extract", ORIGEM % self.versao(), str(destino),
                   "--bbox=%s,%s,%s,%s" % caixa, "--maxzoom=%d" % DETALHES[detalhe][1]]
        if ensaio:
            comando.append("--dry-run")
        return comando

    def estimar(self, pais, detalhe):
        """Tamanho em MB que o mapa vai ocupar, sem o transferir."""
        self._validar(pais, detalhe)
        saida = subprocess.run(self._comando(pais, detalhe, self.pasta / "ensaio.tmp", True),
                               capture_output=True, text=True, timeout=120,
                               creationflags=SEM_JANELA)
        achado = re.search(r"archive size of ([\d.]+) (\w+)", saida.stdout + saida.stderr)
        if not achado:
            raise RuntimeError("Não consegui calcular o tamanho do mapa.")
        valor, unidade = float(achado.group(1)), achado.group(2).upper()
        fator = {"KB": 0.001, "MB": 1, "GB": 1000, "TB": 1e6}.get(unidade, 1)
        return max(1, round(valor * fator))

    def _validar(self, pais, detalhe):
        if pais not in PAISES or detalhe not in DETALHES:
            raise ValueError("País ou detalhe desconhecido.")
        if not self.ferramenta():
            raise RuntimeError("Falta a ferramenta pmtiles na pasta mapa.")

    # ---------- transferir ----------
    def estado(self):
        estado = dict(self.transferencia)
        if estado["ativa"] and estado["pais"]:
            parcial = self.pasta / (estado["pais"] + ".parcial")
            if parcial.exists():
                estado["mb"] = round(parcial.stat().st_size / 1e6)
        return estado

    def transferir(self, pais, detalhe):
        self._validar(pais, detalhe)
        with self._tranca:
            if self.transferencia["ativa"]:
                raise RuntimeError("Já há um mapa a ser transferido.")
            self.transferencia = {"ativa": True, "pais": pais, "mb": 0, "total_mb": 0,
                                  "erro": None, "concluida": None}
        threading.Thread(target=self._trabalho, args=(pais, detalhe), daemon=True).start()

    def _trabalho(self, pais, detalhe):
        parcial = self.pasta / (pais + ".parcial")
        final = self.pasta / (pais + ".pmtiles")
        try:
            self.transferencia["total_mb"] = self.estimar(pais, detalhe)
            saida = subprocess.run(self._comando(pais, detalhe, parcial),
                                   capture_output=True, text=True, creationflags=SEM_JANELA)
            if saida.returncode != 0 or not parcial.exists():
                raise RuntimeError((saida.stderr or saida.stdout or "erro desconhecido").strip()[-300:])
            os.replace(parcial, final)
            self.transferencia.update(ativa=False, concluida=pais,
                                      mb=round(final.stat().st_size / 1e6))
        except Exception as erro:
            try:
                parcial.unlink()
            except OSError:
                pass
            self.transferencia.update(ativa=False, erro=str(erro))
