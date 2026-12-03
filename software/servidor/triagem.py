"""Triagem de sintomas feita pela pen, sem IA.

O modelo pequeno tende a copiar as notas pela ordem (primeiro os cuidados em
casa, depois os sinais de alarme), mesmo quando a pessoa ja descreveu um sinal
de alarme. Aqui procuram-se esses sinais na pergunta com regras fixas, e o
resultado vai para a IA como "AVALIACAO DA PEN", que ela tem de seguir.

triar(pergunta) -> (nivel, motivo, passos) ou None
niveis de saude: "112", "urgencia", "hoje", "apoio"
acoes imediatas (catastrofes): "tsunami", "sismo", "gas", "agua", "fogo",
"ataque", "barragem", "deslizamento". Aqui a primeira frase nao e um numero
de telefone mas o que fazer ja, porque sem rede pode nao haver a quem ligar.

Um padrao que comeca por "!" e o contrario: a regra so bate se NAO aparecer
(por exemplo, "como me preparo para um tsunami?" nao e um tsunami a chegar).
"""
import re
import unicodedata

NIVEIS = {
    "112": "Liga já 112.",
    "urgencia": "Vai já à urgência ou liga já para o SNS 24 (808 24 24 24); se piorar, liga 112.",
    "hoje": "Liga hoje para o SNS 24 (808 24 24 24) ou vai ao médico hoje.",
    "apoio": ("Liga já para a Linha de Prevenção do Suicídio (1411) ou para o aconselhamento psicológico do SNS 24 (808 24 24 24); "
              "se houver perigo imediato, liga 112."),
    # acoes imediatas
    "tsunami": "Afasta-te já da costa, a pé, para um sítio alto ou para o interior, e fica lá durante horas.",
    "sismo": "Baixa-te, protege a cabeça e o pescoço e agarra-te a uma mesa forte até parar.",
    "gas": "Não acendas nada nem mexas em interruptores: abre as janelas, fecha o gás se conseguires e sai já.",
    "agua": "Sobe já para o andar de cima ou para um sítio alto, e não andes nem conduzas dentro da água.",
    "fogo": "Liga 112 e, se mandarem sair ou ainda houver caminho seguro longe do fumo, sai já.",
    "ataque": "Foge já para longe, se houver caminho seguro; se não, esconde-te e tranca a porta; liga 112 quando estiveres a salvo.",
    "barragem": "Sobe já, a pé, para um sítio alto, longe do vale e do rio.",
    "deslizamento": "Sai já de casa e afasta-te da encosta e do caminho por onde a terra pode descer.",
}
SAUDE = {"112", "urgencia", "hoje", "apoio"}
# nao e um perigo a acontecer agora: e preparacao, regresso ou curiosidade
NAO_AGORA = r"!como (me )?(prepar|evit|preven)|preparar|prevenir|depois d|voltar|regress|o que e um|o que e uma|historia|1755|seguro de casa"

# (nivel, motivo, o que fazer enquanto espera, [padroes que TEM de aparecer todos]);
# a ordem conta: a primeira regra que bate ganha
REGRAS = [
    ("apoio", "a pessoa fala em morrer ou em fazer-se mal",
     "Não fiques sozinho; afasta medicamentos, armas e objetos cortantes; diz a alguém de confiança como te sentes.",
     [r"quero morrer|penso em morrer|pensar em morrer|matar-me|me matar|suicid|acabar com (a )?(minha )?vida|fazer-me mal|magoar-me"]),
    # engasgamento: os passos mudam com a pessoa, e o modelo confundia-os
    ("112", "um engasgamento que não deixa respirar pode matar em minutos",
     "Dá até 5 pancadas secas nas costas, entre as omoplatas; numa grávida ou numa pessoa muito forte, as compressões são no centro do peito e não na barriga: até 5; alterna 5 pancadas e 5 compressões no peito até sair; se perder os sentidos, deita-a no chão e começa a reanimação.",
     [r"engasg|asfixi|preso na garganta|presa na garganta", r"gravida|obes|muito forte|muito gord|barriga muito grande"]),
    ("112", "um bebé engasgado que não respira pode morrer em minutos",
     "Nunca faças compressões na barriga; deita o bebé de barriga para baixo no teu antebraço, cabeça mais baixa, e dá até 5 pancadas nas costas; vira-o de costas e faz até 5 compressões no centro do peito com dois dedos; alterna até sair; se perder os sentidos, começa a reanimação.",
     [r"engasg|asfixi|preso na garganta|presa na garganta", r"\bbebe|recem-nascido|\d+ mes(es)?\b", r"!tossir bem|tosse bem|a tossir|consegue tossir|a chorar"]),
    ("112", "um engasgamento que não deixa respirar pode matar em minutos",
     "Inclina a pessoa para a frente e dá até 5 pancadas secas nas costas, entre as omoplatas; se não sair, faz até 5 compressões na barriga, por trás, com o punho acima do umbigo; alterna 5 e 5 até sair; se perder os sentidos, deita-a no chão e começa a reanimação.",
     [r"engasg|asfixi|preso na garganta|presa na garganta", r"nao (consegue|consigo) (respirar|tossir|falar)|esta a ficar (roxo|roxa|azul)|nao respira"]),
    ("112", "uma pessoa que não acorda e só faz roncos ou suspiros de vez em quando não está a respirar normalmente: pode estar em paragem cardíaca",
     "Ruídos e suspiros de vez em quando não contam como respirar: começa já as compressões no centro do peito, com força e depressa (5 a 6 cm, 100 a 120 por minuto), e não pares; o 112 ajuda-te ao telefone.",
     [r"ronc|suspir|gasp|respira de vez em quando|respira mal", r"nao acorda|nao responde|inconsciente|desmai|caid"]),
    ("112", "uma pessoa que não respira normalmente pode estar em paragem cardíaca",
     "Começa já as compressões no centro do peito, com força e depressa (5 a 6 cm, 100 a 120 por minuto), e não pares; se houver um desfibrilhador, manda buscá-lo; o 112 ajuda-te ao telefone.",
     [r"nao respira(?!\s+(bem\s+)?pelo nariz)|deixou de respirar|parou de respirar|sem respirar"]),
    ("112", "febre com pescoço rígido pode ser meningite",
     "Não esperes que a febre baixe; deita a pessoa num sítio calmo e com pouca luz; vigia se fica confusa ou se aparecem manchas na pele.",
     [r"febre|\b3[89]([,.]\d)?\b|\b40\b", r"pescoco (rigido|duro|preso)|nuca (rigida|dura)|rigidez"]),
    ("112", "manchas na pele com febre podem ser uma infeção grave do sangue ou meningite",
     "Não esperes que a febre baixe; carrega um copo de vidro sobre as manchas e diz ao 112 se não desaparecem; vigia a respiração.",
     [r"febre|\b3[89]([,.]\d)?\b", r"manchas|pintas|pintinhas"]),
    ("112", "uma dor de cabeça súbita e muito forte pode ser uma hemorragia no cérebro",
     "Deita a pessoa com a cabeça um pouco levantada; não lhe dês comida nem bebida; aponta a hora em que a dor começou.",
     [r"pior dor|dor de cabeca (subita|muito forte de repente)|de repente.{0,40}(cabeca)|(cabeca).{0,40}de repente"]),
    ("112", "pode ser um AVC",
     "Aponta a hora em que começou; deita a pessoa com a cabeça e os ombros um pouco levantados; não lhe dês comida, bebida nem comprimidos; se perder os sentidos mas respirar, põe-na de lado.",
     [r"boca (ao lado|torta|descaida)|nao consegue falar|fala (estranha|enrolada)|braco sem forca|perna sem forca|(lado|metade) do corpo"]),
    ("112", "dor no peito pode ser um enfarte",
     "Senta a pessoa meio reclinada e não a deixes fazer esforço; desaperta a roupa; se for adulta, estiver acordada e não for alérgica à aspirina, o 112 pode mandar mastigar uma aspirina (cerca de 300 mg): faz o que o 112 disser; se deixar de responder e de respirar normalmente, começa a reanimação.",
     [r"dor (forte )?no peito|aperto no peito|dor no coracao"]),
    ("112", "a respiração está em perigo",
     "Senta a pessoa direita; afasta fumo e o que possa ter causado a falta de ar; se tiver inalador ou caneta de adrenalina, usa-os.",
     [r"nao (consigo|consegue) respirar|labios (roxos|azuis)|nao consegue falar de falta de ar|sufoc"]),
    ("112", "uma convulsão pode precisar de ajuda médica",
     "Afasta objetos à volta; não ponhas nada na boca nem a segures; conta quanto tempo dura; quando parar, põe a pessoa de lado e vê se respira normalmente.",
     [r"convuls|ataque epilet|esta a tremer toda"]),
    ("112", "uma pessoa que não acorda pode estar em perigo de vida",
     "Vê se respira normalmente: se não respira ou só faz ruídos de vez em quando, começa já as compressões no peito; se respira, põe-na de lado e vigia a respiração.",
     [r"nao acorda|inconsciente|perdeu os sentidos e nao|nao responde"]),
    ("112", "uma hemorragia que não para põe a vida em risco",
     "Carrega com força em cima da ferida, com um pano limpo ou uma compressa, e não levantes para espreitar; se for num braço ou numa perna e o sangue não parar com a pressão, aplica um torniquete 5 a 7 cm acima da ferida (nunca em cima de uma articulação), aperta até parar e aponta a hora; não o alivies.",
     [r"sangue|sangra|hemorrag", r"nao para|jorra|em jato|esguicha|muito sangue|nao consigo parar|sangra(r)? muito|a sangrar muito"]),
    ("112", "sangue no vómito ou nas fezes pode ser uma hemorragia interna",
     "Deita a pessoa de lado; não lhe dês comida, bebida nem medicamentos; guarda uma amostra ou tira uma fotografia para mostrar.",
     [r"vomit\w* (com )?sangue|borra de cafe|vomit\w*.{0,30}escur|fezes (pretas|negras)|sangue nas fezes"]),
    ("112", "depois de uma queda, não conseguir mexer ou levantar a perna pode ser uma fratura da anca",
     "Não o levantes nem lhe mexas na perna; tapa-o para não arrefecer e põe uma almofada sob a cabeça.",
     [r"caiu|queda", r"nao (consegue|consigo) (levantar|mexer|andar)|perna (mais curta|rodada)"]),
    ("112", "uma pessoa presa ou esmagada por uma máquina pode ter ferimentos graves por dentro",
     "Não tentes levantar o trator ou a máquina sozinho; se for seguro, desliga o motor e tira a chave; não mexas na pessoa a não ser que haja fogo; se não respirar, começa a reanimação.",
     [r"trator|tractor|maquina|motocultivador|motoenxada|reboque", r"virou|capot|debaixo|preso|presa|esmag|entalad"]),
    ("urgencia", "uma grávida com perda de sangue tem de ser vista",
     "Deita-te sobre o lado esquerdo; não ponhas nada na vagina; leva o boletim da grávida.",
     [r"gravida", r"sangue|sangrar|hemorrag|perder liquido|perdi (as )?aguas"]),
    ("urgencia", "um bebé com menos de 3 meses com febre tem de ser visto",
     "Não dês nenhum medicamento sem falar com um médico; continua a dar de mamar; não o agasalhes a mais.",
     [r"bebe|recem-nascid", r"\b\d\s*semanas|\b(1|2|um|dois) mes(es)?\b|menos de 3 meses|recem-nascid",
      r"febre|\b3[89]([,.]\d)?\b|quente"]),
    ("urgencia", "perder a visão de repente é uma urgência",
     "Não conduzas; aponta a hora em que começou; se tiver boca ao lado ou braço sem força, liga 112.",
     [r"deixei de ver|deixou de ver|perdi a visao|perda (subita )?de visao|nao vejo (nada )?(de|do) um olho|cortina na vista"]),
    ("urgencia", "perder a sensibilidade nas nádegas ou o controlo da urina com dor nas costas é uma urgência",
     "Não esperes pelo dia seguinte; evita fazer força ou carregar pesos.",
     [r"nadegas|zona genital|controlo da urina|urinar sem querer"]),
    ("urgencia", "não conseguir engolir a saliva pode ser um abcesso na garganta",
     "Mantém a pessoa sentada; não a deites; se a respiração piorar, liga 112.",
     [r"engolir a (propria )?saliva|a babar|nao consigo abrir a boca"]),
    ("urgencia", "uma criança pequena com a fralda seca há muitas horas pode estar desidratada",
     "A caminho, dá soro oral, leite ou água aos goles pequenos e muitas vezes.",
     [r"fralda (esta |anda )?seca|nao faz xixi ha|chora sem lagrimas"]),
    ("urgencia", "uma perna inchada, quente e dorida pode ser uma trombose",
     "Não massajes a perna; se aparecer falta de ar ou dor no peito, liga 112.",
     [r"perna inchada|perna (esta )?inchada", r"quente|dorida|doi|vermelha"]),
    ("urgencia", "dor que começa no umbigo e passa para baixo à direita pode ser apendicite",
     "Não comas nem bebas; não tomes laxantes nem anti-inflamatórios; não ponhas calor na barriga.",
     [r"barriga|abdomin", r"(umbigo.{0,60}direit)|(direit.{0,40}em baixo)|(em baixo.{0,20}direit)"]),
    ("urgencia", "ardor a urinar com febre e dor nas costas pode ser uma infeção do rim",
     "Bebe água; leva a lista dos medicamentos que tomas.",
     [r"urin|xixi", r"febre", r"costas|lombar|rim"]),
    ("hoje", "um desmaio, mesmo com recuperação rápida, deve ser visto para perceber a causa",
     "Mantém-na deitada uns minutos e levanta-a devagar; quando estiver bem acordada, dá-lhe água; fica com ela; liga 112 se tiver dor no peito, falta de ar, palpitações, se bateu com a cabeça, se for grávida ou se voltar a desmaiar.",
     [r"desmai|perdeu os sentidos|perdeu a consciencia", r"(ja |entretanto )?(acordou|voltou a si|recuperou|esta acordad)", r"!nao acord|nao respira|convuls"]),
    ("hoje", "pele vermelha, quente e inchada que alastra pode ser uma infeção da pele",
     "Risca com uma caneta o contorno da zona vermelha para ver se alastra; se aparecer febre alta ou arrepios, vai à urgência.",
     [r"vermelh", r"quente", r"inchad", r"cresc|alastr|aument"]),
    ("hoje", "a tensão está muito alta",
     "Volta a medir depois de 5 minutos sentado; não tomes medicação a mais nem pares a que tomas; se aparecer dor no peito, falta de ar, dor de cabeça forte ou fala estranha, liga 112.",
     [r"tensao", r"\b1[89]\d\b|\b2\d\d\b"]),
    ("hoje", "num idoso, ficar confuso de repente é sinal de doença",
     "Vê se tem febre, quanto bebeu e urinou e que medicamentos tomou; se tiver boca ao lado ou braço sem força, liga 112.",
     [r"confus", r"de repente|desde ontem|desde hoje|subitamente"]),
    ("hoje", "febre há mais de 3 dias precisa de ser vista",
     "Continua a beber muitos líquidos; aponta a temperatura de manhã e à noite.",
     [r"febre", r"(ha|desde ha) (\d+|quatro|cinco|seis|sete|uma semana|varios) dias|ha uma semana"]),
    ("hoje", "tosse há várias semanas precisa de ser vista",
     "Aponta se há sangue na tosse, febre, suores à noite ou perda de peso.",
     [r"tosse", r"(\d+|tres|quatro|varias) semanas|um mes|mes inteiro|quase um mes"]),

    # --- acoes imediatas em catastrofes (depois das de saude: um ferido grave vem primeiro)
    ("barragem", "se a barragem ou o dique romper, a água pode chegar em menos de meia hora",
     "Não vás de carro pelo vale abaixo; não esperes para confirmar; avisa quem está contigo; fica no sítio alto até as autoridades dizerem que podes descer.",
     [r"barragem|dique|albufeira", r"sirene|rebent|romp|rotura|ruptura|a ceder|colaps|abriu|partiu", NAO_AGORA]),
    ("tsunami", "o mar a recuar ou a subir de repente é sinal de tsunami, e a primeira onda pode chegar em poucos minutos",
     "Não esperes por avisos nem vás ver o mar; se não conseguires sair da zona baixa, sobe aos andares altos de um prédio de betão; fica no alto durante horas, porque vêm várias ondas.",
     [r"\bmar\b.{0,25}(recu|a subir de repente|subiu de repente|desapare|a fugir|a retirar)|barulho (estranho |forte )?(vindo )?do mar|ruido (estranho |forte )?do mar", NAO_AGORA]),
    ("tsunami", "um sismo forte ou longo junto ao mar pode trazer um tsunami em poucos minutos",
     "Não esperes por avisos nem vás ver o mar; se não conseguires sair da zona baixa, sobe aos andares altos de um prédio de betão; fica no alto durante horas, porque vêm várias ondas.",
     [r"sismo|terramoto|tremor|abalo|tremeu", r"praia|costa|junto ao mar|beira[- ]mar|perto do mar|\bporto\b|marginal",
      r"forte|longo|grande|muito tempo|minuto|custa(va)? (estar|ficar) de pe|nao (conseguia|consigo) estar de pe|tudo a abanar", NAO_AGORA]),
    ("tsunami", "um aviso de tsunami quer dizer que a onda pode chegar em poucos minutos",
     "Não esperes para confirmar nem vás ver o mar; se não conseguires sair da zona baixa, sobe aos andares altos de um prédio de betão; fica no alto durante horas, porque vêm várias ondas.",
     [r"tsunami|maremoto", r"vem ai|esta a chegar|aviso|alerta|agora|quanto tempo tenho|houve|onda", NAO_AGORA]),
    ("sismo", "durante o sismo, o maior perigo são as coisas que caem",
     "Afasta-te de janelas, espelhos e móveis altos; não corras para a rua nem uses elevadores; quando parar, sai com calma pelas escadas; se estás junto ao mar e foi forte ou longo, vai já para um sítio alto.",
     [r"(terra|chao|casa|predio|edificio|tudo|paredes) (esta a |estao a |a )?(tremer|abanar)|(tremer|abanar) (tudo|a casa|o predio|o chao|as paredes)|esta a haver um sismo|sismo agora|terramoto agora|esta a tremer a terra", r"!vento|camiao|comboio|obras|trovao|maquina", NAO_AGORA]),
    ("gas", "uma faísca pode fazer explodir o gás",
     "Não toques em campainhas nem no telemóvel dentro de casa; na rua, liga 112 ou a linha de emergência do gás; avisa os vizinhos; não voltes a entrar até um técnico dizer que é seguro.",
     [r"cheira (muito |imenso )?a gas|cheiro a gas|fuga de gas|\b(ouco|ouve-se|sinto) (o )?gas|gas a sair", NAO_AGORA]),
    ("agua", "a água de uma cheia pode subir muito depressa e arrastar pessoas e carros",
     "Desliga a eletricidade no quadro só se estiveres seco e fora da água; leva água, telemóvel, lanterna e medicamentos para cima; se ficares isolado, faz sinais de uma janela e liga 112.",
     [r"agua.{0,15}(esta a |estar a |a )(subir|entrar)|a entrar agua|agua entrou (em|na|no|dentro|pela)|(casa|cave|rua|garagem|sala|quarto) (esta |ja esta |a ficar )?inundad|agua (pelos|ate aos) joelhos|agua (pela|ate a) cintura|agua a entrar",
      r"!atravess", NAO_AGORA]),
    ("fogo", "um incêndio pode chegar muito depressa e o fumo mata",
     "Não fujas por entre o fumo ou as chamas; se ficares em casa, fecha portas, janelas e estores, tapa as frestas com panos molhados, fecha o gás e fica longe das paredes viradas para o fogo; avisa os vizinhos.",
     [r"(fogo|incendio|chamas|labaredas).{0,30}(esta a chegar|a chegar|aproxima|perto de casa|perto da (minha |nossa )?casa|a vir|ao pe|a minha casa|a nossa casa|na aldeia)|cercad\w* pelo fogo|rodead\w* pelo fogo",
      NAO_AGORA]),
    ("ataque", "num ataque, fugir ou esconder salva mais vidas do que enfrentar",
     "Não pares para ir buscar coisas nem para filmar; desliga o som do telemóvel e fica em silêncio; liga 112 só quando estiveres escondido ou longe; quando a polícia chegar, mostra as mãos vazias e segue as ordens.",
     [r"tiros|tiroteio|atirador|homem armado|homens armados|pessoa armada|ataque terrorista|atentado|esfaque|alguem (com|de) (uma )?(arma|faca|pistola)",
      r"!jogo|filme|serie|tiros d[ae] caca|cacador|foguete|artificio|petardo", NAO_AGORA]),
    ("deslizamento", "um deslizamento pode vir de repente e soterrar a casa",
     "Avisa os vizinhos e ajuda quem tem dificuldade em andar; não voltes para ir buscar coisas; liga 112 de um sítio seguro; afasta-te para os lados do caminho da terra, não para baixo.",
     [r"(terra|encosta|lama|talude|barreira|muro|monte).{0,30}(a cair|a escorregar|a deslizar|a descer|a desabar|desabou|rachas|racha|fissur)|deslizamento|derrocada|aluimento",
      NAO_AGORA]),
]


def _norm(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


# o que a pessoa diz que NAO tem nao pode contar como sinal de alarme
NEGADOS = re.compile(r"\b(sem|nao (tenho|tem|ha|teve|tive))\s+(febre|dor no peito|manchas|sangue)")


SEM_REDE = r"sem rede|sem net|sem internet|nao ha rede|nao tenho rede|sem sinal|isolad|nao consigo ligar|o 112 nao (atende|da)"


def _bate(padroes, t):
    return all(not re.search(p[1:], t) if p.startswith("!") else re.search(p, t) for p in padroes)


def triar(pergunta):
    """A primeira regra que bate. Se for de saude e houver tambem um perigo a
    acontecer (cheira a gas, a agua a subir, fogo), a acao de seguranca entra
    no inicio dos passos: nao se trata um ferido dentro de uma casa com gas."""
    t = NEGADOS.sub(" ", _norm(pergunta))
    for nivel, motivo, passos, padroes in REGRAS:
        if _bate(padroes, t):
            if nivel in SAUDE:
                perigo = next((n for n, _, _, ps in REGRAS if n not in SAUDE and _bate(ps, t)), None)
                if perigo:
                    passos = "Primeiro, a tua segurança e a do ferido: %s Depois: %s" % (
                        NIVEIS[perigo][0].lower() + NIVEIS[perigo][1:], passos[0].lower() + passos[1:])
            if nivel in ("112", "urgencia") and re.search(SEM_REDE, t):
                passos += (" Se não conseguires ligar por falta de rede, sobe a um sítio alto ou aberto e tenta outra vez "
                           "(o 112 passa por qualquer operador); se mesmo assim não der, manda alguém pedir socorro aos "
                           "bombeiros, à GNR ou aos vizinhos, e não deixes a pessoa sozinha.")
            return nivel, motivo, passos
    return None


def e_saude(pergunta):
    """A triagem encontrou sinais de alarme de saude (e nao uma acao de catastrofe)?"""
    r = triar(pergunta)
    return bool(r) and r[0] in SAUDE


def avaliacao(pergunta):
    """Texto para a IA, ou "" se nao houver sinais de alarme."""
    r = triar(pergunta)
    if not r:
        return ""
    nivel, motivo, passos = r
    if nivel in SAUDE:
        return "Nível: %s\nMotivo: %s.\nEnquanto esperas: %s" % (NIVEIS[nivel], motivo, passos)
    return "Ação imediata: %s\nMotivo: %s.\nPassos seguintes: %s" % (NIVEIS[nivel], motivo, passos)


def primeira_frase(pergunta):
    """A primeira frase da resposta, escrita pela pen e nao pelo modelo, para
    que o nivel de urgencia apareca sempre e sempre no inicio."""
    r = triar(pergunta)
    if not r:
        return ""
    nivel, motivo, _ = r
    return "**%s** %s." % (NIVEIS[nivel], motivo[0].upper() + motivo[1:])


# Secoes das notas sobre cuidados em casa, prevencao e casos ligeiros. Com um
# sinal de alarme grave nao vao para a IA: levavam-na a misturar "trata em casa"
# com "liga 112", ou a mandar levantar um idoso com a anca partida.
SECOES_DE_CASA = re.compile(
    r"ligeir|comum|em casa|dia a dia|bons sinais|depois de uma queda|o que verificar|"
    r"prevenir|enxaqueca|azia|prisao de ventre|torcicolo|fungos|sarna|tercolho|olho seco|"
    r"conjuntivite|comichao|tosse de constipacao|gripe e constipacao|tristeza e cansaco")


def notas_para_urgencia(pergunta, excertos):
    """Com sinais de alarme graves, tira das notas as secoes de cuidados em
    casa. Sem sinais (ou com nivel "hoje"), as notas ficam como estao."""
    r = triar(pergunta)
    if not r or r[0] == "hoje" or r[0] not in SAUDE:
        return excertos
    excertos = [e for e in excertos if not SECOES_DE_CASA.search(_norm(e["seccao"]))]
    # numa urgencia com um adulto, a tecnica dos bebes so confunde (o modelo
    # chegou a mandar fazer compressoes com dois dedos a uma gravida engasgada)
    if not re.search(r"\bbebe|recem-nascido|\d+ mes(es)?\b|lactente", _norm(pergunta)):
        excertos = [e for e in excertos if not re.match(r"bebes com menos", _norm(e["seccao"]))]
    return excertos


if __name__ == "__main__":
    # python servidor/triagem.py : confirma que os sinais de alarme sao apanhados
    CASOS = [
        ("Dói-me muito a cabeça, tenho febre e o pescoço rígido.", "112"),
        ("Tive uma dor de cabeça de repente, a pior da minha vida.", "112"),
        ("O meu marido ficou com a boca torta e não consegue falar.", "112"),
        ("O meu pai tem uma dor forte no peito que vai para o braço", "112"),
        ("Apareceram manchas roxas no meu filho e ele tem febre.", "112"),
        ("Vomitei uma coisa escura como borra de café.", "112"),
        ("O meu avô caiu e não consegue levantar a perna.", "112"),
        ("O meu bebé de 6 semanas tem 38,2 de febre.", "urgencia"),
        ("Dói-me a barriga desde manhã, começou no umbigo e agora é em baixo à direita.", "urgencia"),
        ("Estou grávida de 30 semanas e estou a perder sangue.", "urgencia"),
        ("Deixei de ver de um olho de repente.", "urgencia"),
        ("Medi a tensão e tenho 185 por 110 mas sinto-me bem.", "hoje"),
        ("O trator virou com o meu pai debaixo.", "112"),
        ("O meu pai desmaiou e não respira", "112"),
        ("A pessoa faz uns roncos de vez em quando mas não acorda.", "112"),
        ("O sangue da perna não para mesmo a carregar com força.", "112"),
        ("Cortei o dedo a descascar batatas", None),
        ("A pessoa desmaiou mas respira", None),
        ("Quando devo podar a macieira?", None),
        ("As couves estão cheias de lagartas", None),
        ("Já não aguento mais e às vezes penso em morrer.", "apoio"),
        ("Tenho manchas vermelhas mas não tenho febre", None),
        ("Tenho dor de cabeça desde ontem à tarde, sem febre.", None),
        ("Estou constipado, com o nariz entupido e espirros.", None),
        ("Como faço um abrigo fresco com muito calor?", None),
        ("A minha tensão do painel solar está a 18 V", None),
        # acoes imediatas
        ("O mar está a recuar de repente na praia", "tsunami"),
        ("Estou na praia e houve um sismo muito forte", "tsunami"),
        ("Houve um maremoto, quanto tempo tenho?", "tsunami"),
        ("Como me preparo para um tsunami?", None),
        ("Quando posso voltar à praia depois do tsunami?", None),
        ("Está a tremer tudo cá em casa!", "sismo"),
        ("O que faço durante um sismo?", None),
        ("Cheira muito a gás na cozinha", "gas"),
        ("A água está a subir dentro de casa", "agua"),
        ("A rua está inundada, posso atravessar de carro?", None),
        ("O fogo está a chegar à minha casa", "fogo"),
        ("Ouço tiros na rua, o que faço?", "ataque"),
        ("Tocou a sirene da barragem", "barragem"),
        ("A encosta atrás de casa tem rachas e está a escorregar terra", "deslizamento"),
        ("Posso voltar para casa depois do incêndio?", None),
        ("Há tiros e o meu amigo está a sangrar muito, não para", "112"),
        ("Cortei-me e o sangue não para", "112"),
        ("Uma pessoa está a tremer toda e não responde", "112"),
        ("A minha casa está a tremer com o vento", None),
        ("Uma grávida está engasgada e não consegue respirar.", "112"),
        ("O meu bebé de 8 meses engasgou-se com uma uva", "112"),
        ("O meu pai engasgou-se e não consegue respirar", "112"),
        ("O meu filho engasgou-se mas está a tossir bem", None),
        ("O bebé engasgou-se mas está a tossir e a chorar", None),
        ("O meu bebé de 8 meses engasgou-se com uma uva e não respira", "112"),
        ("Os tiros da caça assustam as galinhas", None),
        ("A água da cheia está a entrar na cave", "agua"),
        ("houve uma enchente e a agua entrou em casa", "agua"),
        ("a minha mae desmaiou e ja acordou, e normal?", "hoje"),
        ("O meu pai desmaiou com dor no peito e já acordou", "112"),
        ("Cortei-me na perna, o sangue não para e estamos sem rede", "112"),
        ("Houve um sismo, cheira a gás e o meu pai tem um corte na perna que sangra muito", "112"),
    ]
    erros = 0
    for pergunta, esperado in CASOS:
        r = triar(pergunta)
        obtido = r[0] if r else None
        if obtido != esperado:
            erros += 1
            print("ERRADO: %s -> %s (esperado %s)" % (pergunta, obtido, esperado))
    print("Triagem certa em %d de %d casos." % (len(CASOS) - erros, len(CASOS)))
