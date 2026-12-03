"""Contas feitas pela pen, e nao pelo modelo de IA.

O modelo pequeno erra contas com varios passos (por exemplo, divide as
calorias pelos dias errados). Aqui as contas sao feitas em Python a partir dos
numeros da pergunta, e a IA recebe o resultado ja certo para o explicar.

calcular(pergunta) devolve uma lista de linhas, uma por conta, ou [] se a
pergunta nao tiver nenhuma conta que a pen saiba fazer.
Os valores de referencia sao os dos guias (racionar-comida, gestao-recursos,
eletricidade-basico, chuva-recolher, carregar-aparelhos, energia-solar-dimensionar,
distancias-colheita, rega-horta).
"""
import re
import unicodedata

PALAVRAS_NUMERO = {
    "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5,
    "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10, "doze": 12, "vinte": 20,
}
NUM = r"(\d+(?:[ .]\d{3})*(?:,\d+)?|\d+(?:\.\d+)?|%s)" % "|".join(PALAVRAS_NUMERO)

# calorias por 100 g (ou por unidade indicada), como no guia "Racionar comida"
CALORIAS_100G = [
    ("leite em po", 500), ("frutos secos", 600), ("manteiga de amendoim", 600),
    ("arroz", 350), ("massa", 350), ("esparguete", 350), ("farinha", 350),
    ("feijao", 330), ("grao", 330), ("lentilhas", 330), ("favas", 330),
    ("acucar", 400), ("mel", 300), ("bolachas", 450), ("chocolate", 500),
    ("pao", 250), ("batata", 80), ("aveia", 380), ("azeite", 880), ("oleo", 880),
]
CALORIAS_LATA = [("atum", 240), ("sardinha", 240), ("feijao", 240), ("grao", 240), ("salsichas", 250)]
CALORIAS_LITRO = [("azeite", 8000), ("oleo", 8000)]
CALORIAS_DIA = (1500, 2000)   # racionamento e manutencao, por adulto

# horta: (nome a mostrar, cm entre plantas, cm entre linhas), iguais ao guia distancias-colheita
COMPASSO = [
    ("tomat", "tomate", 45, 90), ("piment", "pimento", 40, 65), ("alfac", "alface", 28, 30),
    ("couve", "couve", 50, 60), ("cebol", "cebola", 12, 28), ("alho", "alho", 12, 28),
    ("cenour", "cenoura", 5, 28), ("beterrab", "beterraba", 10, 30), ("feija", "feijão rasteiro", 10, 45),
    ("courget", "courgette", 90, 100), ("abobor", "abóbora", 150, 200), ("fava", "fava", 22, 55),
    ("ervilh", "ervilha", 5, 50), ("morang", "morangueiro", 30, 40), ("batat", "batata", 30, 65),
    ("milho", "milho", 22, 75), ("espinafr", "espinafre", 10, 30),
]
REGA_VERAO = (4, 6)        # litros por m2 por dia no pico do verao, sem cobertura do solo
BATATA_SEMENTE_KG = 0.05   # cerca de 50 g por batata ou pedaco de semente
BATATA_COLHEITA = (2, 4)   # kg por m2


def _norm(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return texto.replace("m²", "m2")


def _num(s):
    s = s.strip()
    if s in PALAVRAS_NUMERO:
        return float(PALAVRAS_NUMERO[s])
    s = re.sub(r"(?<=\d)[ .](?=\d{3}\b)", "", s)   # 10 000 / 10.000 -> 10000
    return float(s.replace(",", "."))


def _fmt(x, casas=1):
    if abs(x - round(x)) < 0.05:
        return "{:,}".format(int(round(x))).replace(",", " ")
    return ("%.*f" % (casas, x)).replace(".", ",")


def _pessoas(t):
    """Quantas pessoas: soma "2 adultos e 2 criancas", ou "somos 4", "familia de 5", "casal"."""
    partes = re.findall(NUM + r"\s*(?:pessoas?|adultos?|criancas?|idosos?|bebes?|filhos?|miudos?|membros)\b", t)
    if partes:
        return sum(_num(x) for x in partes)
    m = re.search(r"\bsomos\s+" + NUM, t) or re.search(r"\b(?:familia|agregado|grupo|casa) de\s+" + NUM, t)
    if m:
        return _num(m.group(1))
    if re.search(r"\b(um|o nosso|somos um) casal\b|\beu e a minha mulher\b|\beu e o meu marido\b", t):
        return 2.0
    return None


def _dias(t):
    """Os dias que a pessoa quer que as reservas durem ("durante 2 semanas",
    "para 10 dias", "que dure um mes"). "Sem luz ha 3 dias" nao conta."""
    m = re.search(r"(?:durante|para|por|durar|dure|durem|aguentar|aguente)\s+(?:mais\s+)?" + NUM +
                  r"\s*(dias?|semanas?|mes(?:es)?)\b", t)
    if not m:
        m = re.search(r"(?:durante|para|durar|dure|aguentar)\s+(?:mais\s+)?(?:uma?\s+)?(semana|mes)\b", t)
        if m:
            return 7.0 if m.group(1) == "semana" else 30.0
        # "presos uma semana", "3 dias sem luz" (mas nao "ha 3 dias" nem "a 2 dias")
        m = re.search(r"(?<!\bha )(?<!\ba )\b(?:" + NUM[1:-1] + r"|uma?)\s+(dias?|semanas?|mes(?:es)?)\b", t)
        if not m:
            return None
        n = re.match(r"\S+", m.group(0)).group(0)
        n = 1.0 if n in ("um", "uma") else _num(n)
        unidade = m.group(1)
        return n * (7 if unidade.startswith("semana") else 30 if unidade.startswith("mes") else 1)
    n, unidade = _num(m.group(1)), m.group(2)
    return n * (7 if unidade.startswith("semana") else 30 if unidade.startswith("mes") else 1)


# Reserva por adulto para 14 dias, como no guia "Racionar comida" e "Despensa"
RESERVA_14_DIAS = [
    ("arroz ou massa", 3, "kg"), ("leguminosas secas (feijão, grão, lentilhas)", 2, "kg"),
    ("peixe ou carne", 10, "latas"), ("azeite ou óleo", 1, "L"),
    ("açúcar ou mel", 1, "kg"), ("farinha, bolachas ou tostas", 1, "kg"),
    ("leite UHT ou o equivalente em pó", 2, "L"),
]
AGUA_DIA = 3          # litros por pessoa por dia, para beber e cozinhar (ANEPC)
GAS_KWH_KG = 12.7     # energia do butano e do propano, por kg


def _comida(t, original):
    """Devolve (linhas, calorias totais) para a comida nomeada na pergunta.
    "original" e a pergunta em minusculas com acentos, com o mesmo comprimento
    de "t", para mostrar os nomes como a pessoa os escreveu."""
    itens, total = [], 0.0
    padrao = NUM + r"\s*(kg|quilos?|gramas|g|litros?|l|latas?)\s+(?:de\s+)?([a-z][a-z ]{2,25})"
    for m in re.finditer(padrao, t):
        qtd, unidade, nome = _num(m.group(1)), m.group(2), m.group(3)
        kcal = None
        if unidade.startswith("lata"):
            kcal = next((v * qtd for k, v in CALORIAS_LATA if k in nome), None)
        elif unidade in ("l", "litro", "litros"):
            kcal = next((v * qtd for k, v in CALORIAS_LITRO if k in nome), None)
        else:
            gramas = qtd * (1000 if unidade in ("kg", "quilo", "quilos") else 1)
            kcal = next((v * gramas / 100 for k, v in CALORIAS_100G if k in nome), None)
        if kcal:
            nome_original = original[m.start(3):m.end(3)]
            nome_original = re.split(r" e |,", nome_original)[0].strip()
            itens.append("%s %s de %s = %s calorias" % (_fmt(qtd), unidade, nome_original, _fmt(kcal)))
            total += kcal
    return itens, total


def calcular(pergunta):
    """As contas, uma por linha (para a IA explicar)."""
    return _calcular(pergunta)[0]


def resposta_da_conta(pergunta):
    """A resposta direta a uma pergunta de contas, escrita pela pen para ser a
    primeira frase (o modelo chegou a escrever "6 dias e meio" quando a conta
    dava 6,9). None se a pergunta nao for uma destas contas."""
    direta = _calcular(pergunta)[1]
    return direta[0] if direta else None


def _calcular(pergunta):
    t = _norm(pergunta)
    original = pergunta.lower().replace("m²", "m2")
    if len(original) != len(t):      # por seguranca: so usa o original se alinhar
        original = t
    contas, direta = [], []
    pessoas = _pessoas(t)

    # comida: calorias e dias, so quando a pergunta pede uma conta
    # ("lata de atum inchada" nao e pedido de calorias)
    pede_conta = re.search(r"\bdias?\b|quanto tempo|\bdura|\bchega|\bda para|calori|racion|quantos", t)
    itens, total = _comida(t, original) if pede_conta else ([], 0)
    if itens:
        contas.append("Calorias: " + "; ".join(itens) + ". Total: %s calorias." % _fmt(total))
        if pessoas:
            d1 = total / (pessoas * CALORIAS_DIA[0])
            d2 = total / (pessoas * CALORIAS_DIA[1])
            contas.append(
                "Dias de comida para %s pessoas: %s ÷ (%s × %s calorias por dia) = %s dias em racionamento; "
                "a %s calorias por dia, %s dias." % (
                    _fmt(pessoas), _fmt(total), _fmt(pessoas), CALORIAS_DIA[0], _fmt(d1),
                    CALORIAS_DIA[1], _fmt(d2)))
            direta.append("Dá para cerca de %s dias em racionamento (1500 calorias por pessoa por dia), "
                          "ou %s dias a comer normalmente (2000)." % (_fmt(d1), _fmt(d2)))

    dias = _dias(t)
    # comida: quanto por dia para durar os dias pedidos
    if itens and pessoas and dias:
        por_dia = total / (pessoas * dias)
        linha = ("Para durar %s dias: %s calorias ÷ (%s pessoas × %s dias) = %s calorias por pessoa por dia." % (
            _fmt(dias), _fmt(total), _fmt(pessoas), _fmt(dias), _fmt(por_dia, 0)))
        if por_dia < 1200:
            falta = (1500 * pessoas * dias) - total
            linha += (" É menos de 1200 calorias por dia: não chega para %s dias. Para 1500 calorias por pessoa "
                      "por dia faltam %s calorias (cerca de %s kg de arroz ou massa)." % (
                          _fmt(dias), _fmt(falta), _fmt(falta / 3500)))
            direta.insert(0, "Não chega: para durar %s dias, cada pessoa só teria cerca de %s calorias por dia, "
                             "e o mínimo em racionamento é 1200 a 1500; faltam cerca de %s kg de arroz ou massa." % (
                                 _fmt(dias), _fmt(por_dia, 0), _fmt(falta / 3500)))
        else:
            direta.insert(0, "Para durar %s dias, cada pessoa pode comer cerca de %s calorias por dia." % (
                _fmt(dias), _fmt(por_dia, 0)))
        contas.append(linha)

    # reserva a ter: "quanta comida/agua preciso para 4 pessoas durante 2 semanas"
    quer_reserva = re.search(r"quant[ao]s?\b|o que (precis|comprar|guardar|devo ter|levar)|precis|guardar|reserva|comprar", t)
    geral = re.search(r"o que (precis|comprar|guardar|devo ter|devemos ter|levar)", t)
    if pessoas and dias and quer_reserva and not itens:
        if (geral or re.search(r"\bagua\b", t)) and not re.search(NUM + r"\s*litros?", t):
            contas.append("Água para beber e cozinhar: %s pessoas × %s dias × %s litros = %s litros. Para lavar e para a "
                          "higiene é preciso mais: o mínimo humanitário (Sphere) é 7,5 a 15 litros por pessoa por dia." % (
                              _fmt(pessoas), _fmt(dias), AGUA_DIA, _fmt(pessoas * dias * AGUA_DIA)))
            direta.append("Precisas de cerca de %s litros de água para beber e cozinhar (%s pessoas × %s dias × 3 litros), "
                          "mais a água para a higiene." % (_fmt(pessoas * dias * AGUA_DIA), _fmt(pessoas), _fmt(dias)))
        if geral or re.search(r"comida|aliment|mantimento|comer|despensa|reserva|compras", t):
            f = pessoas * dias / 14.0
            contas.append("Reserva de comida: a lista para 1 adulto e 2 semanas × %s (%s pessoas × %s dias ÷ 14). "
                          "Dá cerca de 1500 a 2000 calorias por pessoa por dia." % (
                              _fmt(f), _fmt(pessoas), _fmt(dias)))
            lista = ", ".join("%s %s de %s" % (_fmt(q * f), u, nome.split(" (")[0]) for nome, q, u in RESERVA_14_DIAS)
            agua = re.match(r"Precisas de cerca de (\S+) litros", direta[-1]) if direta else None
            if agua:   # a pergunta e geral: agua e comida numa so frase
                direta.pop()
                lista = "%s litros de água para beber e cozinhar, %s" % (agua.group(1), lista)
            direta.insert(0, "Para %s pessoas durante %s dias precisas de cerca de: %s, e sal." % (
                _fmt(pessoas), _fmt(dias), lista))

    # gas de botija: horas de bico aceso
    g = re.search(r"botija", t)
    if g and re.search(r"dura|quanto tempo|quantos dias|horas|chega|da para", t):
        k = re.search(NUM + r"\s*(?:kg|quilos?)", t)
        kg = _num(k.group(1)) if k else 13.0
        kwh = kg * GAS_KWH_KG
        linha = ("Gás: uma botija de %s kg tem cerca de %s kWh (%s kg × 12,7). Um bico médio (cerca de 2 kW) gasta "
                 "cerca de 160 g por hora: dá cerca de %s horas de bico aceso; com um bico pequeno, até %s horas; "
                 "com o bico grande no máximo, cerca de %s horas." % (
                     _fmt(kg), _fmt(kwh, 0), _fmt(kg), _fmt(kwh / 2, 0), _fmt(kwh / 1, 0), _fmt(kwh / 3, 0)))
        h = re.search(NUM + r"\s*horas?\s+(?:por|ao)\s+dia", t)
        if h and _num(h.group(1)):
            linha += " A %s horas por dia com o bico médio: cerca de %s dias." % (
                _fmt(_num(h.group(1))), _fmt(kwh / 2 / _num(h.group(1)), 0))
            direta.append("Uma botija de %s kg dá para cerca de %s dias a cozinhar %s horas por dia com um bico médio." % (
                _fmt(kg), _fmt(kwh / 2 / _num(h.group(1)), 0), _fmt(_num(h.group(1)))))
        else:
            direta.append("Uma botija de %s kg dá cerca de %s horas de bico médio aceso (de %s a %s horas, conforme o "
                          "bico e a chama)." % (_fmt(kg), _fmt(kwh / 2, 0), _fmt(kwh / 3, 0), _fmt(kwh, 0)))
        contas.append(linha)

    # agua de beber
    m = re.search(NUM + r"\s*litros?\s+de\s+agua", t)
    if not m and re.search(r"\bagua\b", t):
        m = re.search(NUM + r"\s*litros?\b(?!\s+de\s+(?:azeite|oleo|leite|gasoleo|gasolina))", t)
    if m and pessoas and "chuv" not in t:
        litros = _num(m.group(1))
        contas.append("Dias de água: %s litros ÷ (%s pessoas × 3 litros por dia) = %s dias." % (
            _fmt(litros), _fmt(pessoas), _fmt(litros / (pessoas * 3))))
        direta.append("A água dá para cerca de %s dias, a 3 litros por pessoa por dia (só para beber e cozinhar)." % (
            _fmt(litros / (pessoas * 3))))

    # medicamentos: "toma 2 por dia" ou "toma 3 comprimidos por dia", e o total que resta
    UNID = r"(comprimidos|capsulas|doses|saquetas|ampolas)"
    k = re.search(NUM + r"\s*(?:" + UNID + r"\s*)?(?:por dia|ao dia|vezes por dia|vezes ao dia)", t)
    if k:
        totais = [m for m in re.finditer(NUM + r"\s*" + UNID, t) if not (k.start() <= m.start() < k.end())]
        if totais and _num(k.group(1)):
            n, por_dia = _num(totais[0].group(1)), _num(k.group(1))
            contas.append("Dias de medicamento: %s %s ÷ %s por dia = %s dias." % (
                _fmt(n), totais[0].group(2), _fmt(por_dia), _fmt(n / por_dia)))
            direta.append("Os %s %s dão para %s dias, a %s por dia." % (
                _fmt(n), totais[0].group(2), _fmt(n / por_dia), _fmt(por_dia)))

    # bateria: energia e horas
    v = re.search(NUM + r"\s*v\b", t)
    ah = re.search(NUM + r"\s*ah\b", t)
    w = re.search(NUM + r"\s*w\b", t)
    if v and ah:
        wh = _num(v.group(1)) * _num(ah.group(1))
        linha = "Energia da bateria: %s V × %s Ah = %s Wh." % (_fmt(_num(v.group(1))), _fmt(_num(ah.group(1))), _fmt(wh))
        if w and _num(w.group(1)):
            p = _num(w.group(1))
            linha += (" Com um aparelho de %s W: %s Wh ÷ %s W = %s horas se usasses a bateria toda; "
                      "na prática, %s horas com bateria de chumbo (usa-se metade) ou %s horas com LiFePO4 (80 %%)." % (
                          _fmt(p), _fmt(wh), _fmt(p), _fmt(wh / p), _fmt(wh * 0.5 / p), _fmt(wh * 0.8 / p)))
        contas.append(linha)
    elif w and re.search(r"amper|corrente|puxa", t):
        p = _num(w.group(1))
        tensao = _num(v.group(1)) if v else 230.0
        contas.append("Corrente: %s W ÷ %s V = %s A." % (_fmt(p), _fmt(tensao), _fmt(p / tensao)))

    # agua da chuva
    a = re.search(NUM + r"\s*(?:m2|metros quadrados)", t)
    mm = re.search(NUM + r"\s*mm\b", t)
    if a and mm:
        area, chuva = _num(a.group(1)), _num(mm.group(1))
        contas.append("Água da chuva: %s m² × %s mm × 0,8 (perdas) = %s litros." % (
            _fmt(area), _fmt(chuva), _fmt(area * chuva * 0.8)))

    # power bank
    mahs = [_num(x) for x in re.findall(NUM + r"\s*mah", t)]
    if len(mahs) >= 2 and mahs[1]:
        contas.append("Cargas do power bank: %s mAh × 0,65 ÷ %s mAh = %s cargas." % (
            _fmt(mahs[0]), _fmt(mahs[1]), _fmt(mahs[0] * 0.65 / mahs[1])))
    elif len(mahs) == 1 and re.search(r"telemovel|telefone|smartphone", t):
        contas.append("Cargas do power bank: %s mAh × 0,65 ÷ 4000 a 5000 mAh (bateria de um telemóvel atual) = "
                      "%s a %s cargas." % (_fmt(mahs[0]), _fmt(mahs[0] * 0.65 / 5000), _fmt(mahs[0] * 0.65 / 4000)))
        direta.append("Um power bank de %s mAh carrega um telemóvel cerca de %s a %s vezes." % (
            _fmt(mahs[0]), _fmt(mahs[0] * 0.65 / 5000), _fmt(mahs[0] * 0.65 / 4000)))

    # painel solar
    m = re.search(NUM + r"\s*wh\s+(?:por|ao)\s+dia", t)
    if m:
        wh = _num(m.group(1))
        contas.append("Painel solar: %s Wh ÷ 2,5 horas de sol no inverno ÷ 0,7 = %s W; "
                      "no verão, com 4,5 horas de sol: %s W." % (
                          _fmt(wh), _fmt(wh / 2.5 / 0.7, 0), _fmt(wh / 4.5 / 0.7, 0)))
    # horta: plantas numa area, batata de semente, rega
    a = re.search(NUM + r"\s*(?:m2|metros quadrados|metros2)", t)
    if a and not re.search(NUM + r"\s*mm\b", t):
        area = _num(a.group(1))
        cultura = next((c for c in COMPASSO if c[0] in t), None)
        if area and cultura and re.search(r"planta|cabe|quant|semear|semente|caber", t):
            _, nome, e, l = cultura
            n = area * 10000 / (e * l)
            contas.append("Plantas de %s em %s m²: %s m² ÷ (%s m × %s m) = cerca de %s plantas." % (
                nome, _fmt(area), _fmt(area), _fmt(e / 100, 2), _fmt(l / 100, 2), _fmt(n, 0)))
            if nome == "batata":
                contas.append("Batata de semente: %s batatas × 50 g = cerca de %s kg. Colheita esperada: "
                              "%s m² × 2 a 4 kg = %s a %s kg." % (
                                  _fmt(n, 0), _fmt(n * BATATA_SEMENTE_KG), _fmt(area),
                                  _fmt(area * BATATA_COLHEITA[0], 0), _fmt(area * BATATA_COLHEITA[1], 0)))
        if area and re.search(r"\breg(a|ar|o|as)\b|regad", t):
            contas.append("Rega no pico do verão, sem palha no chão: %s m² × 4 a 6 litros = %s a %s litros por dia, "
                          "ou %s a %s litros por semana; com palha e gota a gota, bastante menos." % (
                              _fmt(area), _fmt(area * REGA_VERAO[0], 0), _fmt(area * REGA_VERAO[1], 0),
                              _fmt(area * REGA_VERAO[0] * 7, 0), _fmt(area * REGA_VERAO[1] * 7, 0)))
    return contas, direta
