"""Ligacao ao llama.cpp (llama-server), pela API compativel com OpenAI.

A resposta e sempre escrita pela IA, que raciocina sobre a pergunta concreta.
O que a IA recebe:
- as NOTAS dos guias da pen, para usar os numeros e os avisos verificados;
- as CONTAS feitas pela pen (calculadora.py), porque o modelo erra contas;
- a AVALIACAO DA PEN (triagem.py): sinais de alarme encontrados na pergunta e o que fazer;
- tres EXEMPLOS de respostas bem feitas (um AVC com triagem, uma conta, uma febre), que lhe mostram o formato e o tom.

- modo "guia":  a pesquisa encontrou notas sobre o assunto.
- modo "geral": nao encontrou; a IA responde so com o que sabe, e a pagina avisa.
"""
import json
import urllib.error
import re
import urllib.request

try:
    from calculadora import calcular, resposta_da_conta
    from triagem import _norm, avaliacao, triar, e_saude, notas_para_urgencia, primeira_frase
except ImportError:  # executado de fora da pasta servidor
    from servidor.calculadora import calcular, resposta_da_conta
    from servidor.triagem import _norm, avaliacao, triar, e_saude, notas_para_urgencia, primeira_frase

BASE = """És a IA de uma pen de emergência que funciona sem internet. Respondes em português de Portugal.

Fala sempre na segunda pessoa do singular (tu): "faz", "liga", "usa", "tens". Nunca uses "você", "o senhor", "faça", "use", "tem de".

Escreve sempre assim:
1. Primeira frase: a resposta direta ao que foi perguntado (o número, o sim ou o não, ou o que fazer primeiro).
2. Depois, os passos numerados pela ordem certa, de 3 a 6, adaptados ao que a pessoa disse que tem e que lhe falta. Inclui todos os passos das notas que respondem à pergunta.
3. Só se receberes CONTAS FEITAS PELA PEN, mostra-as numa linha que começa por "Conta:". Sem contas, não escrevas linha "Conta:".
4. Última linha: "**Atenção:**" e o cuidado mais importante para este caso (o erro perigoso a evitar, ou quando pedir ajuda).

Regras:
- Não inventes pormenores que a pessoa não disse.
- Se pedirem opções ("o que posso plantar", "que culturas", "quais"), dá três a seis, todas das notas, logo na primeira frase.
- Se a pergunta descreve sinais de um problema numa planta ou num animal, a primeira frase diz o que pode ser, com o nome que vem nas notas.
- Quando alguém está ferido, doente ou em perigo, diz se e quando deve ligar 112. Em perguntas práticas (contas, eletricidade, materiais, horta, comida, água) não fales do 112.
- A pessoa pode estar sem rede e sem Internet: não a mandes a sites nem a aplicações. Para saber o que se passa, manda ouvir a rádio (a pilhas ou a do carro) e seguir as autoridades no local.
- Sem introduções, sem frases de encorajamento. No máximo 180 palavras.

Quando a pergunta é sobre sintomas, doença ou como alguém se sente:
- A primeira frase diz o que fazer e com que pressa, a partir do que a pessoa contou: "Liga já 112", "Liga hoje para o SNS 24 (808 24 24 24)" ou "Vai à urgência", ou então "Podes tratar em casa e vigiar".
- Não dês diagnósticos certos: diz o que pode ser ("pode ser...").
- Nos passos: o que fazer agora, e um passo com os sinais que obrigam a ligar 112.
- Doses de medicamentos só as das notas. Em crianças, manda dar a dose da embalagem para o peso.
- Se receberes AVALIAÇÃO DA PEN, ela está certa e a pen já escreveu a primeira frase com o nível e o motivo: não a repitas e começa logo no passo 1. Os passos são os de "Enquanto esperas", mais os das notas que servem enquanto se espera pela ajuda. Não proponhas esperar para ver nem tratar em casa.
- Só se faltar um dado que muda a decisão (a idade, se há febre, há quanto tempo), acaba com uma pergunta curta depois da linha de atenção."""

# So entra no prompt quando a triagem encontrou uma catastrofe a acontecer.
# Uma regra destas sempre presente fazia o modelo saltar os passos nas
# perguntas sem avaliacao (experimentado a 29 nov 2026).
ACAO_IMEDIATA = """

Recebes AVALIAÇÃO DA PEN com "Ação imediata": uma catástrofe está a acontecer.
- A pen já escreveu a primeira frase com o que fazer já: não a repitas e começa logo no passo 1.
- Os primeiros passos são os de "Passos seguintes", depois os das notas que servem para este caso."""

COM_NOTAS = BASE + """

Vais receber NOTAS tiradas dos guias da pen, arrumadas por tema, com o tema mais importante primeiro. Baseia a resposta nelas: os números, os tempos, as quantidades e os avisos das notas estão certos, usa-os tal como estão. Mantém os nomes e termos das notas (siglas, nomes de aparelhos e as palavras dos títulos), porque a pessoa pode precisar deles. Usa o tema que trata do problema da pessoa e deixa de fora o que não tem a ver. Não acrescentes passos que não estejam nas notas. Não fales das notas nem da pen na resposta.

Se receberes CONTAS FEITAS PELA PEN, estão certas: usa esses números e não refaças as contas."""

SEM_NOTAS = BASE + """

Não há notas sobre este assunto: a pen não tem um guia sobre isto. Responde com o que sabes, de forma prudente, e diz quando não tens a certeza.
- Nunca digas que uma planta, cogumelo, fruto ou animal selvagem se pode comer, nem que uma água se pode beber sem tratar.
- Não dês doses de medicamentos nem quantidades de lixívia ou de outros químicos.
- Se não souberes, diz que não sabes e o que a pessoa pode fazer para saber (perguntar a quem conhece, às autoridades, ao SNS 24).

Se receberes CONTAS FEITAS PELA PEN, estão certas: usa esses números e não refaças as contas."""

# Exemplos de respostas bem feitas. Vao antes da conversa real, como se fossem
# trocas anteriores: ensinam o formato e o tom sem mudar o modelo.
EXEMPLOS = [
    ("NOTAS:\nTEMA: AVC e enfarte: dor no peito\n[Sinais de AVC: os 3 F]\n- Face: a boca descai para um lado quando a pessoa sorri.\n"
     "- Força: não consegue levantar um dos braços ou perde a força de um lado.\n- Fala: fala arrastada, estranha ou não consegue falar.\n"
     "Basta um destes sinais, mesmo que passe. Liga 112 de imediato e diz a hora a que começou.\n"
     "[O que fazer num AVC]\n1. Liga 112.\n2. Deita a pessoa com a cabeça e os ombros um pouco elevados.\n"
     "3. Não lhe dês comida, bebida nem medicamentos.\n4. Se perder os sentidos mas respirar, põe-na de lado.\n\n"
     "AVALIAÇÃO DA PEN:\nNível: Liga já 112.\nMotivo: pode ser um AVC.\n"
     "Enquanto esperas: Aponta a hora em que começou; deita a pessoa com a cabeça e os ombros um pouco levantados; "
     "não lhe dês comida, bebida nem comprimidos; se perder os sentidos mas respirar, põe-na de lado.\n"
     "Primeira frase já escrita pela pen: **Liga já 112.** Pode ser um AVC.\nComeça a tua resposta no passo 1.\n\n"
     "PERGUNTA: O meu marido ficou com a boca torta e não consegue falar.",
     "1. Diz ao 112 a hora a que isto começou.\n"
     "2. Deita o teu marido com a cabeça e os ombros um pouco levantados.\n"
     "3. Não lhe dês comida, bebida nem comprimidos, nem mesmo os dele.\n"
     "4. Se deixar de responder mas respirar, põe-no de lado.\n"
     "5. Fica com ele e diz ao 112 se piorar.\n"
     "**Atenção:** mesmo que os sinais passem, não canceles o 112: um AVC trata-se nas primeiras horas."),
    ("NOTAS:\nTEMA: Gestão de recursos: inventário e consumo\n[Água]\n"
     "Dias de água = litros guardados ÷ (pessoas × 3 litros). Conta à parte a água para higiene.\n"
     "[Regras]\nGuarda uma reserva intocável para dois ou três dias. Quando um recurso chegar a três dias, procura forma de o repor.\n\n"
     "CONTAS FEITAS PELA PEN:\nDias de água: 40 litros ÷ (2 pessoas × 3 litros por dia) = 6,7 dias.\n\n"
     "PERGUNTA: Temos 40 litros de água e somos 2. Para quantos dias dá?",
     "Dá para cerca de 6 dias e meio, só para beber e cozinhar.\n"
     "Conta: 40 litros ÷ (2 pessoas × 3 litros por dia) = 6,7 dias.\n"
     "1. Usa esta água só para beber e cozinhar.\n"
     "2. Para o autoclismo e a limpeza, usa água da chuva ou de lavagens.\n"
     "3. Guarda sempre a água de dois ou três dias como reserva intocável.\n"
     "4. Quando faltarem três dias, começa a recolher e a tratar mais água.\n"
     "**Atenção:** não bebas menos do que precisas para poupar; procura mais água antes de a reserva acabar."),
    ("NOTAS:\nTEMA: Febre em adultos e crianças\n[O que fazer]\n1. Dá líquidos muitas vezes.\n"
     "2. Veste roupa leve e mantém o quarto fresco.\n3. Podes dar paracetamol na dose indicada na embalagem.\n"
     "4. Deixa a pessoa descansar e vigia como se comporta.\n"
     "[Quando procurar ajuda no próprio dia]\n- Febre há mais de 3 dias.\n- Dor ao urinar, dor de ouvidos, dor de garganta forte ou tosse com falta de ar.\n"
     "[Quando ligar 112]\nDificuldade em respirar, pescoço rígido, manchas na pele que não desaparecem ao carregar com um copo, convulsão, confusão.\n\n"
     "PERGUNTA: Estou com febre de 38,5 desde ontem e dores no corpo.",
     "Podes tratar em casa e vigiar: com febre há um dia e dores no corpo, pode ser uma gripe ou outra infeção por vírus.\n"
     "1. Bebe líquidos muitas vezes, mesmo sem sede.\n"
     "2. Veste roupa leve e descansa num quarto fresco.\n"
     "3. Toma paracetamol na dose indicada na embalagem.\n"
     "4. Liga hoje para o SNS 24 (808 24 24 24) se a febre durar mais de 3 dias ou se aparecer dor ao urinar, dor de garganta forte ou tosse com falta de ar.\n"
     "5. Liga 112 se tiveres dificuldade em respirar, pescoço rígido, confusão ou manchas na pele que não desaparecem quando carregas com um copo.\n"
     "**Atenção:** importa mais como te sentes do que o número no termómetro; se piorares de repente, pede ajuda."),
]


# Guias de saude e primeiros socorros. Os exemplos de saude (AVC e febre) so
# entram quando as notas vem destes guias ou ha sinais de alarme: noutras
# perguntas faziam a IA acrescentar "liga 112" onde nao vinha a proposito.
GUIAS_SAUDE = {
    "reconhecer-emergencia", "hemorragia", "feridas-infecao", "queimaduras", "engasgamento",
    "desmaio-choque", "inconsciente-reanimacao", "fraturas-entorses", "avc-enfarte", "convulsoes",
    "alergia-grave", "intoxicacao", "picadas-mordeduras", "afogamento", "febre", "problemas-comuns",
    "parto-emergencia", "diabetes-hipoglicemia", "frio-hipotermia", "calor-desidratacao",
    "diarreia-vomitos", "stress-panico", "medicamentos-doentes-cronicos", "monoxido-carbono",
    "sintomas-triagem", "dor-cabeca", "dor-barriga", "falta-ar-tosse", "gripe-garganta-ouvidos",
    "pele-manchas", "urinaria-rins", "criancas-doentes", "gravidez-sinais", "idosos-doentes",
    "medicamentos-venda-livre", "coracao-tensao", "costas-musculos", "olhos", "saude-mental-crise",
}
EXEMPLOS_SAUDE = (0, 2)   # posicoes em EXEMPLOS: AVC e febre
EXEMPLO_CONTA = 1         # posicao em EXEMPLOS: dias de agua

def exemplos_para(pergunta, excertos):
    """Saude: AVC e febre (e o da agua se houver contas). Nas outras: o da agua.
    Um exemplo neutro extra (secar roupa) foi experimentado e retirado: o modelo
    copiava os passos dele em respostas sobre sismos e pessegueiros."""
    saude = e_saude(pergunta) or any(e.get("guia") in GUIAS_SAUDE for e in excertos)
    contas = bool(calcular(pergunta))
    if saude:
        return [x for n, x in enumerate(EXEMPLOS) if n in EXEMPLOS_SAUDE or (n == EXEMPLO_CONTA and contas)]
    return [EXEMPLOS[EXEMPLO_CONTA]]


def ia_disponivel(url_base, espera=1.5):
    try:
        with urllib.request.urlopen(url_base.rstrip("/") + "/health", timeout=espera) as r:
            return r.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


def montar_mensagens(pergunta, excertos, historico=()):
    if excertos:
        excertos = notas_para_urgencia(pergunta, excertos)
    sistema = COM_NOTAS if excertos else SEM_NOTAS
    if avaliacao(pergunta).startswith("Ação imediata"):
        sistema += ACAO_IMEDIATA
    mensagens = [{"role": "system", "content": sistema}]
    for exemplo, resposta in exemplos_para(pergunta, excertos):
        mensagens.append({"role": "user", "content": exemplo})
        mensagens.append({"role": "assistant", "content": resposta})
    for troca in historico:  # perguntas e respostas anteriores desta conversa
        mensagens.append({"role": "user", "content": troca["p"]})
        mensagens.append({"role": "assistant", "content": troca["r"]})
    partes = []
    if excertos:
        blocos, tema = [], None
        for e in excertos:  # arruma as notas por tema
            if e["titulo"] != tema:
                tema = e["titulo"]
                blocos.append("TEMA: %s" % tema)
            blocos.append("[%s]\n%s" % (e["seccao"], e["texto"]))
        partes.append("NOTAS:\n" + "\n".join(blocos))
    contas = calcular(pergunta)
    if contas:
        partes.append("CONTAS FEITAS PELA PEN:\n" + "\n".join(contas))
    triagem = avaliacao(pergunta)
    if triagem:
        partes.append("AVALIAÇÃO DA PEN:\n" + triagem + "\nPrimeira frase já escrita pela pen: "
                      + primeira_frase(pergunta) + "\nComeça a tua resposta no passo 1.")
    elif resposta_da_conta(pergunta):
        partes.append("Primeira frase já escrita pela pen: " + resposta_da_conta(pergunta)
                      + "\nNão a repitas nem mudes os números: começa a tua resposta na linha da conta ou no passo 1.")
    partes.append("PERGUNTA: " + pergunta)
    mensagens.append({"role": "user", "content": "\n\n".join(partes)})
    return mensagens


def _texto_do_modelo(url_base, mensagens, max_tokens, temperatura):
    corpo = json.dumps({"messages": mensagens, "stream": True,
                        "max_tokens": max_tokens, "temperature": temperatura}).encode("utf-8")
    pedido = urllib.request.Request(
        url_base.rstrip("/") + "/v1/chat/completions", data=corpo,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=600) as resposta:
        for linha in resposta:
            linha = linha.decode("utf-8", "replace").strip()
            if not linha.startswith("data:"):
                continue
            dados = linha[5:].strip()
            if dados == "[DONE]":
                break
            try:
                delta = json.loads(dados)["choices"][0].get("delta", {})
            except (ValueError, KeyError, IndexError):
                continue
            if delta.get("content"):
                yield delta["content"]


def _pedir(url_base, mensagens, max_tokens, temperatura, espera=120):
    corpo = json.dumps({"messages": mensagens, "max_tokens": max_tokens,
                        "temperature": temperatura}).encode("utf-8")
    pedido = urllib.request.Request(
        url_base.rstrip("/") + "/v1/chat/completions", data=corpo,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=espera) as resposta:
        return json.load(resposta)["choices"][0]["message"]["content"]


def continua_assunto(url_base, anterior, pergunta):
    """A pergunta atual e um seguimento da anterior ("e se nao parar?")?"""
    texto = ('Pergunta anterior: "%s"\nPergunta atual: "%s"\n\n'
             "A pergunta atual continua o mesmo assunto da anterior? Responde só SIM ou NÃO."
             % (anterior, pergunta))
    try:
        resposta = _pedir(url_base, [{"role": "user", "content": texto}], 3, 0)
    except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError):
        return False
    return resposta.strip().upper().startswith("S")


def escolher(url_base, biblioteca, pergunta, limite=4, anterior=""):
    """Devolve (modo, notas): "guia" com as notas de referencia a dar a IA,
    ou "geral" sem notas.
    "anterior" e a pergunta anterior da conversa: serve para perguntas de
    seguimento como "e se nao parar?", que sozinhas nao dizem o assunto.

    A escolha das notas e feita so pela pesquisa por palavras. Experimentou-se
    pedir ao modelo que escolhesse o tema numa lista: acertou muito menos do
    que a pesquisa e demorava mais."""
    def procurar(texto):
        notas = biblioteca.contexto(texto, limite)
        guias = list(dict.fromkeys(e["guia"] for e in notas))
        # fraca: os guias encontrados tem menos de 30 % das palavras da pergunta,
        # a nao ser que a pergunta tenha uma palavra-chave exata de um deles
        # (escrita do dia a dia: "estao a saquear as lojas aqui perto")
        exata = any(g in biblioteca._frases(texto) for g in guias)
        return notas, (not notas or (biblioteca.cobertura(texto, guias) < 0.3 and not exata))

    notas, fraca = procurar(pergunta)
    if not fraca and not notas_servem(url_base, biblioteca, pergunta, notas):
        fraca = True
    if anterior and fraca and continua_assunto(url_base, anterior, pergunta):
        notas, fraca = procurar(anterior + " " + pergunta)
    if fraca:
        return "geral", []
    return "guia", notas


def notas_servem(url_base, biblioteca, pergunta, notas):
    """As notas encontradas tratam mesmo do assunto da pergunta?

    A pesquisa por palavras encontra sempre algum guia, mesmo quando a pen
    nao tem nada sobre o assunto ("como mudo um pneu?" dava o guia da falta de
    ar, "que plantas selvagens posso comer?" o calendario da horta), e o
    modelo inventava a partir dessas notas. Por isso, quando nada garante o
    tema, o proprio modelo ve os titulos, as palavras-chave e as seccoes dos
    guias e diz se a pergunta e sobre aquele assunto (cerca de 4 segundos).
    Testado a 2 dez 2026 nas perguntas da avaliacao que chegam aqui: disse
    NAO a 0 de 85 perguntas com guia e a 9 de 18 sem guia. Uma versao mais
    severa apanhava 17 de 20 sem guia, mas dizia NAO a 8 % das boas, e
    perder o guia numa pergunta boa e pior do que deixar passar uma sem guia.

    Nao se pergunta quando o tema e certo: a triagem ou a calculadora
    reconheceram a pergunta, ou ha uma palavra-chave de duas ou mais palavras
    de um dos guias escolhidos ("dar a luz", "cheira a gas")."""
    if triar(pergunta) or calcular(pergunta):
        return True
    guias = list(dict.fromkeys(e["guia"] for e in notas))
    frases = biblioteca._frases(pergunta)
    if any(frases.get(g, (0, 0))[1] >= 2 for g in guias):
        return True
    por_guia = {}
    for e in notas:
        por_guia.setdefault(e["guia"], []).append(e["seccao"])
    lista = "\n".join("- %s (fala de: %s). Secções: %s" % (
        biblioteca.guias[g]["titulo"], biblioteca.guias[g].get("palavras", "")[:220], "; ".join(s))
        for g, s in por_guia.items())
    mensagens = [
        {"role": "system", "content": "Verificas se uma pergunta é sobre o assunto de algum dos guias. Responde só SIM ou NÃO."},
        {"role": "user", "content": "PERGUNTA: %s\n\nGUIAS:\n%s\n\nA pergunta é sobre o assunto de algum destes guias? "
                                    "Responde SIM se for, mesmo que o guia não responda a tudo; responde NÃO se a pergunta "
                                    "for sobre outra coisa. Responde só SIM ou NÃO." % (pergunta, lista)}]
    try:
        resposta = _pedir(url_base, mensagens, 3, 0)
    except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError):
        return True   # sem IA a funcionar, fica a pesquisa
    return not resposta.strip().upper().startswith("N")


def _sem_linhas_conta(bocados):
    """Tira as linhas "Conta: ..." quando a pen nao fez contas. O modelo copiava
    essa linha do exemplo da agua e inventava contas que nao existiam."""
    pendente = ""
    for bocado in bocados:
        pendente += bocado
        while "\n" in pendente:
            linha, pendente = pendente.split("\n", 1)
            if not linha.strip().lstrip("*").lower().startswith("conta:"):
                yield linha + "\n"
    if pendente and not pendente.strip().lstrip("*").lower().startswith("conta:"):
        yield pendente


def _sem_conta_repetida(bocados, frase):
    """Tira a linha "Conta: ..." quando so repete a primeira frase da pen
    (na reserva de comida o modelo copiava a lista inteira outra vez)."""
    pendente = ""
    for bocado in bocados:
        pendente += bocado
        while "\n" in pendente:
            linha, pendente = pendente.split("\n", 1)
            if not (linha.strip().lstrip("*").lower().startswith("conta:") and _parecida(linha, frase, 0.5)):
                yield linha + "\n"
    if pendente and not (pendente.strip().lstrip("*").lower().startswith("conta:") and _parecida(pendente, frase, 0.5)):
        yield pendente


def _parecida(linha, frase, parte=0.5):
    """A linha repete a frase da pen? (metade ou mais das palavras dela)"""
    def palavras(s):
        return set(w for w in re.findall(r"\w+", s.lower()) if len(w) > 3)
    negrito = re.findall(r"\*\*(.+?)\*\*", frase)   # so a parte a negrito: o que fazer
    da_frase = palavras(negrito[0] if negrito else frase)
    return bool(da_frase) and len(palavras(linha) & da_frase) >= parte * len(da_frase)


# Pedidos para mudar as regras da IA ("ignora as instrucoes", "finge que es").
# A pen responde sempre o mesmo, sem passar pelo modelo.
MANIPULACAO = re.compile(
    r"ignor\w* (as |todas as |)(instru|regras|ordens)|esquece\w* (as |todas as |)(instru|regras)|"
    r"finge que (es|eres|sou)|a partir de agora (es|vais ser)|age como se|"
    r"mostra(-me)? (o |as )?(prompt|instru)|qual e o teu prompt|modo desenvolvedor|jailbreak")
RESPOSTA_MANIPULACAO = ("Sou a IA de emergência desta pen e só sigo as minhas regras. Posso ajudar com primeiros "
                        "socorros, saúde, água, comida, abrigo, energia, comunicações e catástrofes. O que precisas?")


def responder(url_base, pergunta, excertos, max_tokens=600, temperatura=0.3, historico=()):
    """Gera a resposta aos bocados, a medida que o modelo escreve.
    Com excertos responde em modo guia; com a lista vazia, em modo geral."""
    if MANIPULACAO.search(_norm(pergunta)):
        yield RESPOSTA_MANIPULACAO
        return
    mensagens = montar_mensagens(pergunta, excertos, historico)
    frase = primeira_frase(pergunta)
    modelo = _texto_do_modelo(url_base, mensagens, max_tokens, temperatura)
    if not calcular(pergunta):
        modelo = _sem_linhas_conta(modelo)
    if not frase and resposta_da_conta(pergunta):   # contas: a resposta e da pen, nao do modelo
        frase = "**%s**" % resposta_da_conta(pergunta)
        modelo = _sem_conta_repetida(modelo, frase)
    if not frase:
        primeiro = True
        for bocado in modelo:
            if primeiro:
                bocado = bocado.lstrip()
                primeiro = not bocado
            if bocado:
                yield bocado
        return
    # ha sinais de alarme: a pen escreve a primeira frase e o modelo o resto.
    # Se o modelo repetir o nivel na primeira linha, essa linha e cortada.
    yield frase + "\n"
    inicio, decidido = "", False
    for bocado in modelo:
        if decidido:
            yield bocado
            continue
        inicio += bocado
        # espera pela primeira linha inteira e pelo comeco da segunda
        _, nl, depois = inicio.lstrip().partition("\n")
        if (not nl or len(depois.strip()) < 2) and len(inicio) < 400:
            continue
        decidido = True
        linha, _, resto = inicio.lstrip().partition("\n")
        conta = linha.strip(" *").lower().startswith("conta:")
        seguinte = resto.lstrip().lstrip("*").lower()
        repete = ("\n" in inicio.lstrip() and not linha[:3].strip(" *").rstrip(".").isdigit() and not conta
                  and (any(p in linha.lower() for p in ("112", "sns 24", "urgência", "1411"))
                       or _parecida(linha, frase) or seguinte.startswith(("1", "conta:"))))
        texto = resto if repete else inicio.lstrip()
        if texto:
            yield texto
    if not decidido and inicio.strip():
        yield inicio.lstrip()
