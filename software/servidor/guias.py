"""Leitura e pesquisa dos guias de emergencia.

Cada guia e um ficheiro Markdown na pasta guias/, com um cabecalho:

    ---
    titulo: Hemorragia grave
    fonte: de onde veio o texto
    estado: rascunho | fontes (verificado com fontes, falta revisão profissional) | verificado
    palavras: sinonimos e termos que as pessoas usam (opcional)
    ---

O texto e partido em excertos (um por seccao "## ...") e indexado com o
FTS5 do SQLite. Se o SQLite instalado nao tiver FTS5, usa-se uma pesquisa
simples em Python.
"""
import re
import sqlite3
import unicodedata
from pathlib import Path

PALAVRAS_VAZIAS = set("""
a o as os um uma uns umas de do da dos das em no na nos nas por para com sem
que e ou se como quando onde qual quais quem meu minha meus minhas me te lhe
ao aos este esta isto esse essa isso aquele aquela aquilo ja nao sim muito
mais menos tem ter tenho estou esta estao ser sou foi fazer faco devo posso
preciso deve pode ha algum alguma alguem agora depois antes sobre ate entre
the eu tu ele ela nos eles elas seu sua
usar uso usa usas usam faz fazes ficar fico dar ver vou vai quero queria
""".split())


def normalizar(texto):
    """Minusculas e sem acentos, para comparar palavras."""
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


# Como as pessoas escrevem de facto: grafia antiga, erros comuns, termos do
# Brasil e palavras do dia a dia. Aplica-se so a pergunta, ja sem acentos,
# e troca a palavra pela que os guias usam.
CORRECOES = [
    # grafia de antes do Acordo Ortografico
    (r"\belectric", "eletric"), (r"\binfecc", "infec"), (r"\bprotecc", "protec"),
    (r"\baccao\b", "acao"), (r"\bdirecc", "direc"), (r"\bactu", "atu"),
    # erros comuns
    (r"\bhemorr?ag[ei]a", "hemorragia"), (r"\bhemoragia", "hemorragia"),
    (r"\b(convulcao|combulsao|convulsao|convulcoes|convulsoes)\b", "convulsao"),
    (r"\bqueimadora", "queimadura"), (r"\b(tsunamy|tisunami|tsunamis)\b", "tsunami"),
    (r"\b(infarto|infarte|enfarto|enfarte)\b", "enfarte"),
    (r"\bdesfr?ibr?ilh?ador", "desfibrilhador"),
    # escrita de mensagem
    (r"\b(tou|to)\b", "estou"), (r"\btamos\b", "estamos"), (r"\boq\b", "o que"), (r"\bpa\b", "para"), (r"\bq\b", "que"), (r"\bpq\b", "porque"),
    (r"\bn\b", "nao"), (r"\bmt\b", "muito"),
    # sinonimos e termos do dia a dia
    (r"\bmaremotos?\b", "tsunami"), (r"\benchentes?\b", "cheia"),
    (r"\bgarrotes?\b", "torniquete"), (r"\bnet\b", "internet"),
    (r"\b(atm|caixa automatica|caixa multibanco)\b", "multibanco"),
    # Brasil
    (r"\bcelular(es)?\b", "telemovel"), (r"\bgeladeira\b", "frigorifico"),
    (r"\bfreezer\b", "congelador"), (r"\bxocolate", "chocolate"), (r"\bbanheiro\b", "casa de banho"),
    (r"\bonibus\b", "autocarro"),
]


def corrigir(texto):
    """Pergunta normalizada e com as correcoes acima aplicadas."""
    texto = normalizar(texto)
    for padrao, troca in CORRECOES:
        texto = re.sub(padrao, troca, texto)
    return texto


def termos(pergunta):
    """Palavras uteis de uma pergunta, ja normalizadas e corrigidas."""
    palavras = re.findall(r"[a-z0-9]+", corrigir(pergunta))
    return [p for p in palavras if len(p) > 2 and p not in PALAVRAS_VAZIAS]


def raiz(palavra):
    """Raiz aproximada: 'queimei' e 'queimadura' partilham 'queim'."""
    if len(palavra) > 5:
        return palavra[:5]
    return palavra[:4] if len(palavra) == 5 else palavra  # 'poupo' e 'poupar' -> 'poup'


def ler_guia(caminho):
    texto = caminho.read_text(encoding="utf-8")
    meta = {"id": caminho.stem, "titulo": caminho.stem, "fonte": "", "estado": "rascunho", "palavras": ""}
    corpo = texto
    if texto.startswith("---"):
        partes = texto.split("---", 2)
        if len(partes) == 3:
            for linha in partes[1].strip().splitlines():
                if ":" in linha:
                    chave, valor = linha.split(":", 1)
                    meta[chave.strip().lower()] = valor.strip()
            corpo = partes[2].strip()
    meta["corpo"] = corpo
    return meta


def partir_em_excertos(guia):
    """Um excerto por seccao '## '. O texto antes da primeira seccao conta como introducao."""
    excertos = []
    seccao, linhas = "Resumo", []

    def fechar():
        texto = "\n".join(linhas).strip()
        if texto:
            excertos.append({"guia": guia["id"], "titulo": guia["titulo"],
                             "seccao": seccao, "texto": texto,
                             "palavras": guia.get("palavras", "")})

    for linha in guia["corpo"].splitlines():
        if linha.startswith("## "):
            fechar()
            seccao, linhas = linha[3:].strip(), []
        elif linha.startswith("# "):
            continue
        else:
            linhas.append(linha)
    fechar()
    return excertos


class Biblioteca:
    def __init__(self, pasta):
        self.pasta = Path(pasta)
        self.guias = {}
        self.excertos = []
        self.bd = None
        self.carregar()

    def carregar(self):
        self.guias = {}
        self.excertos = []
        for caminho in sorted(self.pasta.glob("*.md")):
            guia = ler_guia(caminho)
            self.guias[guia["id"]] = guia
            self.excertos.extend(partir_em_excertos(guia))
        self._indexar()

    def _indexar(self):
        try:
            bd = sqlite3.connect(":memory:", check_same_thread=False)
            bd.execute("create virtual table ix using fts5(titulo, seccao, texto, palavras, "
                       "tokenize='unicode61 remove_diacritics 2')")
            for n, e in enumerate(self.excertos):
                bd.execute("insert into ix(rowid, titulo, seccao, texto, palavras) values (?,?,?,?,?)",
                           (n, e["titulo"], e["seccao"], e["texto"], e["palavras"]))
            bd.commit()
            self.bd = bd
        except sqlite3.OperationalError:
            self.bd = None  # sem FTS5: usa a pesquisa simples

    def lista(self):
        return [{"id": g["id"], "titulo": g["titulo"], "fonte": g["fonte"], "estado": g["estado"]}
                for g in self.guias.values()]

    def _frases(self, pergunta):
        """Palavras-chave dos guias que aparecem, tal e qual, na pergunta
        ('dar a luz', 'cheira a gas'). Devolve por guia (pontos extra, tamanho
        da frase mais comprida). Frases mais compridas valem mais."""
        texto = " " + " ".join(re.findall(r"[a-z0-9]+", corrigir(pergunta))) + " "
        achadas = {}
        for gid, guia in self.guias.items():
            for frase in guia.get("palavras", "").split(","):
                frase = " ".join(re.findall(r"[a-z0-9]+", normalizar(frase)))
                if len(frase) > 2 and " " + frase + " " in texto:
                    pontos, maior = achadas.get(gid, (0, 0))
                    n = len(frase.split())
                    achadas[gid] = (pontos + 6 * n, max(maior, n))
        return achadas

    def _bonus_frases(self, pergunta):
        return {gid: pontos for gid, (pontos, _) in self._frases(pergunta).items()}

    def tem_frase(self, pergunta, guia_id):
        """A pergunta aponta claramente para este guia? Sim se e curta e
        contem uma palavra-chave dele. Perguntas compridas misturam assuntos
        (a queimadura, o apagao, a falta de agua), e ai uma palavra-chave
        solta nao diz qual e o problema principal."""
        return guia_id in self._frases(pergunta) and len(termos(pergunta)) <= 6

    def notas(self, guias_ids):
        """Todos os excertos dos guias indicados, pela ordem em que foram escritos."""
        return [self._publico(e, 0) for gid in guias_ids
                for e in self.excertos if e["guia"] == gid]

    def pesquisar(self, pergunta, limite=4):
        palavras = termos(pergunta)
        bonus = self._bonus_frases(pergunta)
        if not palavras and not bonus:
            return []
        achados = {}
        if palavras and self.bd is not None:
            consulta = " OR ".join('"%s"*' % raiz(p) for p in dict.fromkeys(palavras))
            # titulo e palavras-chave pesam mais do que a seccao, e a seccao mais do que o texto
            linhas = self.bd.execute(
                "select rowid, bm25(ix, 6.0, 3.0, 1.0, 4.0) as pontos from ix "
                "where ix match ? order by pontos limit 40", (consulta,)).fetchall()
            achados = {n: -p for n, p in linhas}
        elif palavras:
            achados = self._pesquisa_simples(palavras)
        # guias com uma palavra-chave exata na pergunta entram sempre e sobem
        for n, e in enumerate(self.excertos):
            if e["guia"] in bonus:
                achados[n] = achados.get(n, 0) + bonus[e["guia"]]
        ordem = sorted(achados.items(), key=lambda par: -par[1])[:limite]
        return [self._publico(self.excertos[n], round(p, 3)) for n, p in ordem]

    def cobertura(self, pergunta, guias_ids):
        """Parte das palavras da pergunta (0 a 1) que aparecem nos guias dados.
        Um valor baixo quer dizer que os guias so tocam no assunto de raspao."""
        if isinstance(guias_ids, str):
            guias_ids = [guias_ids]
        raizes = set(raiz(p) for p in termos(pergunta))
        guias = [self.guias[gid] for gid in guias_ids if gid in self.guias]
        if not raizes or not guias:
            return 0.0
        texto = normalizar(" ".join(" ".join([g["titulo"], g.get("palavras", ""), g["corpo"]]) for g in guias))
        return sum(1 for r in raizes if r in texto) / len(raizes)

    def contexto(self, pergunta, limite=4):
        """Notas de referencia a dar a IA, com a seccao mais relevante primeiro.

        Pergunta curta: o melhor guia inteiro e, se outro guia for quase tao
        relevante, as duas melhores seccoes dele.
        Pergunta comprida: costuma misturar assuntos (a queimadura, o apagao,
        a falta de agua), por isso traz notas de ate tres guias: o principal
        inteiro e as duas melhores seccoes dos outros.
        Os temas de perigo de vida vao sempre a frente."""
        achados = self.pesquisar(pergunta, 120)
        if not achados:
            return []
        pontos = {}
        for e in achados:  # melhor pontuacao de cada guia
            pontos[e["guia"]] = max(pontos.get(e["guia"], 0), e["pontos"])
        ordem = sorted(pontos, key=lambda gid: -pontos[gid])
        comprida = len(termos(pergunta)) > 6
        if comprida:
            escolhidos = [gid for gid in ordem[:min(limite, 3)] if pontos[gid] >= 0.6 * pontos[ordem[0]]]
        else:
            escolhidos = [gid for gid in ordem[:2] if pontos[gid] >= 0.85 * pontos[ordem[0]]]
        if comprida:
            # numa pergunta comprida, um tema de perigo de vida com palavra-chave
            # exata entra mesmo um pouco abaixo do corte ("o meu filho queimou a
            # mao... estamos sem agua por causa do apagao"); muito abaixo nao entra
            # ("gotas de lixivia" nao e uma intoxicacao)
            frases = self._frases(pergunta)
            for gid in ordem[:6]:
                if (gid not in escolhidos and gid in frases and self.guias[gid].get("urgencia") == "vital"
                        and pontos[gid] >= 0.55 * pontos[ordem[0]]):
                    escolhidos.append(gid)
        # o que pode matar em minutos passa para a frente
        escolhidos.sort(key=lambda gid: self.guias[gid].get("urgencia") != "vital")
        raizes = set(raiz(p) for p in termos(pergunta))
        # numeros da pergunta ("24 horas", "3 dias") ajudam a escolher a seccao certa
        numeros = set(re.findall(r"\b\d+\b", normalizar(pergunta)))

        def interesse(e):
            # palavras da pergunta que aparecem na seccao; o titulo da seccao vale o triplo
            cabeca, corpo = normalizar(e["seccao"]), normalizar(e["texto"])
            pontos = sum(3 * (r in cabeca) + (r in corpo) for r in raizes)
            return pontos + sum(4 for n in numeros if re.search(r"\b%s\b" % n, cabeca))

        notas = []
        for n, gid in enumerate(escolhidos):
            do_guia = [e for e in self.excertos if e["guia"] == gid]
            por_interesse = sorted(do_guia, key=lambda e: -interesse(e))   # empates: ordem do guia
            if numeros:
                # a pergunta diz um numero ("24 horas", "3 dias"): tira as seccoes
                # cujo titulo fala de outro numero, para a IA nao as confundir
                def outro_numero(e):
                    nums = set(re.findall(r"\b\d+\b", normalizar(e["seccao"])))
                    return bool(nums) and not (nums & numeros)
                if any(set(re.findall(r"\b\d+\b", normalizar(e["seccao"]))) & numeros for e in do_guia):
                    do_guia = [e for e in do_guia if not outro_numero(e)]
                    por_interesse = [e for e in por_interesse if not outro_numero(e)]
            if n == 0:
                # guia principal inteiro: numa pergunta curta, a seccao mais relevante primeiro;
                # numa comprida, pela ordem do guia, que comeca pelo essencial
                boas = do_guia if comprida else por_interesse
            else:
                escolha = por_interesse[:2]
                boas = [e for e in do_guia if e in escolha]
            notas += [self._publico(e, pontos[gid]) for e in boas]
        return notas

    def _pesquisa_simples(self, palavras):
        raizes = [raiz(p) for p in palavras]
        achados = {}
        for n, e in enumerate(self.excertos):
            titulo = normalizar(e["titulo"] + " " + e["seccao"] + " " + e["palavras"])
            texto = normalizar(e["texto"])
            pontos = sum(6 * (r in titulo) + min(texto.count(r), 3) for r in raizes)
            if pontos:
                achados[n] = pontos
        return achados

    @staticmethod
    def _publico(excerto, pontos):
        return {"guia": excerto["guia"], "titulo": excerto["titulo"],
                "seccao": excerto["seccao"], "texto": excerto["texto"], "pontos": pontos}
