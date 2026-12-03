// Página da pen de sobrevivência (fase 1). Sem dependências além do mapa.
const $ = (id) => document.getElementById(id);

// ---------- texto ----------
function escapar(t) {
  return t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
function emLinha(t) {
  return escapar(t).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/`(.+?)`/g, "<code>$1</code>");
}
// Markdown simples: títulos, listas e parágrafos. Chega para os guias e para a IA.
function markdown(texto) {
  const saida = [];
  let lista = null;
  const fechar = () => { if (lista) { saida.push("</" + lista + ">"); lista = null; } };
  for (const bruta of texto.split("\n")) {
    const linha = bruta.trim();
    let m;
    if (!linha) { fechar(); continue; }
    if ((m = linha.match(/^#{1,6}\s+(.*)/))) { fechar(); saida.push("<h3>" + emLinha(m[1]) + "</h3>"); continue; }
    if ((m = linha.match(/^\d+[.)]\s+(.*)/))) {
      if (lista !== "ol") { fechar(); saida.push("<ol>"); lista = "ol"; }
      saida.push("<li>" + emLinha(m[1]) + "</li>"); continue;
    }
    if ((m = linha.match(/^[-*•]\s+(.*)/))) {
      if (lista !== "ul") { fechar(); saida.push("<ul>"); lista = "ul"; }
      saida.push("<li>" + emLinha(m[1]) + "</li>"); continue;
    }
    fechar();
    saida.push("<p>" + emLinha(linha) + "</p>");
  }
  fechar();
  return saida.join("");
}

// ---------- separadores ----------
let mapaIniciado = false;
document.querySelectorAll("nav button").forEach((botao) => {
  botao.addEventListener("click", () => {
    document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("ativo", b === botao));
    document.querySelectorAll(".vista").forEach((v) => v.classList.remove("ativa"));
    $("vista-" + botao.dataset.vista).classList.add("ativa");
    if (botao.dataset.vista === "mapa") iniciarMapa();
  });
});

// ---------- estado ----------
let estado = { ia: false, guias: 0, mapa: false };
async function verEstado() {
  try {
    estado = await (await fetch("/api/estado")).json();
    $("estado").textContent =
      (estado.ia ? "IA ligada" : "IA desligada ou a carregar") +
      " · " + estado.guias + " notas de referência · " + (estado.mapa ? "mapa disponível" : "sem mapa");
  } catch (e) {
    $("estado").textContent = "Sem ligação ao servidor da pen.";
  }
}

// ---------- guias ----------
async function carregarFichas() {
  const guias = await (await fetch("/api/guias")).json();
  $("fichas").innerHTML = "";
  for (const g of guias) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = g.titulo;
    b.addEventListener("click", () => abrirGuia(g.id));
    $("fichas").appendChild(b);
  }
}
async function abrirGuia(id) {
  const g = await (await fetch("/api/guia?id=" + encodeURIComponent(id))).json();
  const NOTAS = {
    verificado: "",
    fontes: '<p class="rascunho">Verificado com fontes oficiais; ainda falta a revisão por um profissional.</p>',
  };
  const aviso = g.estado in NOTAS ? NOTAS[g.estado] :
    '<p class="rascunho">Texto de rascunho, ainda não verificado com uma fonte oficial.</p>';
  const fonte = g.fonte ? '<p class="rascunho">Fontes: ' + escapar(g.fonte) + "</p>" : "";
  const nota = aviso + (g.estado === "rascunho" ? "" : fonte);
  $("guia").innerHTML = "<h2>" + escapar(g.titulo) + "</h2>" + nota +
    markdown(g.corpo.replace(/^# .*$/m, ""));
  $("guia").hidden = false;
  $("guia").scrollIntoView({ behavior: "smooth", block: "start" });
}

// ---------- perguntar ----------
const GERAL = '<p class="nota">A pen não tem notas de referência sobre este assunto: a IA respondeu só com o que sabe. Confirma antes de agir.</p>';
const SEM_IA = '<p class="nota">A IA ainda não está ligada (pode estar a carregar). Enquanto isso, isto é o que as fichas de consulta dizem.</p>';
const NADA = "<p>A IA ainda não está ligada e as fichas de consulta não têm nada sobre isso. Tenta de novo daqui a pouco.</p>";
let historico = [];   // trocas desta conversa: { p: pergunta, r: resposta }

function botoesFontes(caixa, fontes, rotulo) {
  const ids = [...new Map(fontes.map((f) => [f.guia, f.titulo])).entries()];
  if (!ids.length) return;
  const div = document.createElement("div");
  div.className = "fonte";
  div.append(rotulo);
  for (const [id, titulo] of ids) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = titulo;
    b.addEventListener("click", () => abrirGuia(id));
    div.appendChild(b);
  }
  caixa.appendChild(div);
}

$("form-pergunta").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const pergunta = $("pergunta").value.trim();
  if (!pergunta) return;
  $("enviar").disabled = true;
  $("enviar").textContent = "A pensar…";

  // cada troca é um cartão; o mais recente fica em cima
  const troca = document.createElement("div");
  troca.className = "troca";
  const titulo = document.createElement("p");
  titulo.className = "pergunta";
  titulo.textContent = pergunta;
  const corpo = document.createElement("div");
  corpo.className = "texto";
  corpo.innerHTML = '<p class="estado-ia">A IA está a pensar…</p>';
  const rodape = document.createElement("div");
  troca.append(titulo, corpo, rodape);
  $("conversa").prepend(troca);
  $("nova-conversa").hidden = false;
  $("pergunta").value = "";

  let modo = "guia";
  let texto = "";
  let fontes = [];
  try {
    const r = await fetch("/api/perguntar", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pergunta, historico }),
    });
    const leitor = r.body.getReader();
    const descodificador = new TextDecoder();
    let resto = "";
    for (;;) {
      const { done, value } = await leitor.read();
      if (done) break;
      resto += descodificador.decode(value, { stream: true });
      const linhas = resto.split("\n");
      resto = linhas.pop();
      for (const l of linhas) {
        if (!l.trim()) continue;
        const m = JSON.parse(l);
        if (m.tipo === "modo") {
          modo = m.modo;
          fontes = m.fontes || [];
          $("enviar").textContent = "A escrever…";
        } else if (m.tipo === "texto") {
          texto += m.t;
          corpo.innerHTML = (modo === "geral" ? GERAL : "") + markdown(texto);
        } else if (m.tipo === "sem_ia") {
          const excertos = m.excertos || [];
          corpo.innerHTML = excertos.length ? SEM_IA + excertos.map((f) =>
            "<h3>" + escapar(f.titulo + ": " + f.seccao) + "</h3>" + markdown(f.texto)).join("") : NADA;
        } else if (m.tipo === "erro") {
          corpo.innerHTML = markdown(texto) + '<p class="nota">A IA parou a meio. Tenta de novo.</p>';
        }
      }
    }
    if (texto) {
      historico.push({ p: pergunta, r: texto });
      historico = historico.slice(-3);
      botoesFontes(rodape, fontes, "Notas que a IA consultou: ");
    }
  } catch (e) {
    corpo.innerHTML = "<p>Não consegui falar com o servidor da pen.</p>";
  } finally {
    $("enviar").disabled = false;
    $("enviar").textContent = "Perguntar";
    verEstado();
  }
});
$("pergunta").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("form-pergunta").requestSubmit(); }
});
$("nova-conversa").addEventListener("click", () => {
  historico = [];
  $("conversa").innerHTML = "";
  $("nova-conversa").hidden = true;
});

// ---------- mapa ----------
let mapa = null;
let mapaAtual = null;
let infoMapas = null;
let estiloBase = null;
let sondagem = null;

async function iniciarMapa() {
  if (!mapaIniciado) {
    mapaIniciado = true;
    maplibregl.addProtocol("pmtiles", new pmtiles.Protocol().tile);
    estiloBase = await (await fetch("estilo-mapa.json")).text();
    $("abrir-mapas").addEventListener("click", () => abrirPainel(true));
    $("fechar-mapas").addEventListener("click", () => abrirPainel(false));
    $("pais").addEventListener("change", estimarTamanho);
    $("detalhe").addEventListener("change", estimarTamanho);
    $("transferir").addEventListener("click", transferirMapa);
  }
  await atualizarMapas();
  const guardado = lerPreferencia();
  const escolha = infoMapas.instalados.find((m) => m.id === guardado) || infoMapas.instalados[0];
  if (escolha) { if (!mapa) mostrarMapa(escolha); } else { abrirPainel(true); }
  if (infoMapas.transferencia.ativa) { abrirPainel(true); acompanhar(); }
}

function lerPreferencia() { try { return localStorage.getItem("mapa"); } catch (e) { return null; } }
function guardarPreferencia(id) { try { localStorage.setItem("mapa", id); } catch (e) { /* sem armazenamento */ } }

async function atualizarMapas() {
  infoMapas = await (await fetch("/api/mapas")).json();
  if (!$("pais").options.length) {
    for (const p of infoMapas.paises) $("pais").add(new Option(p.nome, p.id));
    for (const d of infoMapas.detalhes) $("detalhe").add(new Option(d.nome, d.id));
    $("detalhe").value = "medio";
  }
  const lista = $("lista-mapas");
  lista.innerHTML = "";
  for (const m of infoMapas.instalados) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = m.nome + " (" + m.mb + " MB)";
    b.classList.toggle("atual", m.id === mapaAtual);
    b.addEventListener("click", () => { mostrarMapa(m); abrirPainel(false); });
    lista.appendChild(b);
  }
  const tem = infoMapas.instalados.length > 0;
  $("titulo-mapas").textContent = tem ? "Mapas" : "Escolhe o teu país";
  $("texto-mapas").textContent = tem
    ? "Toca num mapa guardado para o abrir, ou transfere outro país. A transferência precisa de internet."
    : "A pen guarda só o mapa da zona que escolheres, para poupar espaço. A transferência precisa de internet e faz-se uma só vez.";
  $("fechar-mapas").hidden = !tem;
  if (!infoMapas.ferramenta) {
    $("transferir").disabled = true;
    $("tamanho").textContent = "Falta a ferramenta pmtiles na pasta mapa (ver mapa/LER-ME.txt).";
  }
}

function abrirPainel(aberto) {
  $("painel-mapas").hidden = !aberto;
  $("abrir-mapas").hidden = aberto || !mapa;
  if (aberto && infoMapas && infoMapas.ferramenta && !infoMapas.transferencia.ativa) estimarTamanho();
}

function mostrarMapa(m) {
  mapaAtual = m.id;
  guardarPreferencia(m.id);
  const origem = location.origin;
  const estilo = JSON.parse(estiloBase.replaceAll("__ORIGEM__/mapa/portugal.pmtiles",
    origem + "/mapa/" + encodeURIComponent(m.id) + ".pmtiles").replaceAll("__ORIGEM__", origem));
  estilo.glyphs = origem + "/fontes/{fontstack}/{range}.pbf";
  if (mapa) mapa.remove();
  mapa = new maplibregl.Map({
    container: "mapa", style: estilo, center: [0, 30], zoom: 1, attributionControl: { compact: true },
  });
  mapa.addControl(new maplibregl.NavigationControl(), "top-right");
  mapa.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-left");
  // No PC (localhost) o browser dá a posição; na pen virá do GPS do rádio.
  mapa.addControl(new maplibregl.GeolocateControl({
    positionOptions: { enableHighAccuracy: true }, trackUserLocation: true,
  }), "top-right");
  const enquadrar = (c) => mapa.fitBounds([[c[0], c[1]], [c[2], c[3]]], { padding: 20, animate: false });
  if (m.caixa) enquadrar(m.caixa);
  else new pmtiles.PMTiles(origem + "/mapa/" + encodeURIComponent(m.id) + ".pmtiles").getHeader()
    .then((h) => enquadrar([h.minLon, h.minLat, h.maxLon, h.maxLat])).catch(() => {});
  $("abrir-mapas").hidden = false;
  document.querySelectorAll("#lista-mapas button").forEach((b) => b.classList.remove("atual"));
}

let pedidoTamanho = 0;
async function estimarTamanho() {
  const meu = ++pedidoTamanho;
  $("tamanho").textContent = "A calcular o tamanho…";
  $("transferir").disabled = true;
  try {
    const r = await (await fetch("/api/mapas/estimar?pais=" + $("pais").value + "&detalhe=" + $("detalhe").value)).json();
    if (meu !== pedidoTamanho) return;
    if (r.erro) { $("tamanho").textContent = r.erro; return; }
    $("tamanho").textContent = "Este mapa ocupa cerca de " + formatarMB(r.mb) + ".";
    $("transferir").disabled = false;
  } catch (e) {
    if (meu === pedidoTamanho) $("tamanho").textContent = "Não consegui calcular o tamanho. Há ligação à internet?";
  }
}
function formatarMB(mb) { return mb >= 1000 ? (mb / 1000).toFixed(1).replace(".", ",") + " GB" : mb + " MB"; }

async function transferirMapa() {
  $("transferir").disabled = true;
  const r = await (await fetch("/api/mapas/transferir", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ pais: $("pais").value, detalhe: $("detalhe").value }),
  })).json();
  if (r.erro) { $("tamanho").textContent = r.erro; $("transferir").disabled = false; return; }
  acompanhar();
}

function acompanhar() {
  $("progresso").hidden = false;
  $("transferir").disabled = true;
  clearInterval(sondagem);
  sondagem = setInterval(async () => {
    const e = await (await fetch("/api/mapas/estado")).json();
    if (e.ativa) {
      // a ferramenta reserva o ficheiro inteiro logo no início, por isso não há percentagem fiável
      $("texto-progresso").textContent = e.total_mb
        ? "A transferir cerca de " + formatarMB(e.total_mb) + ". Pode demorar alguns minutos; não feches o servidor."
        : "A preparar…";
      return;
    }
    clearInterval(sondagem);
    $("progresso").hidden = true;
    $("transferir").disabled = false;
    if (e.erro) { $("tamanho").textContent = "A transferência falhou: " + e.erro; return; }
    await atualizarMapas();
    await verEstado();
    const novo = infoMapas.instalados.find((m) => m.id === e.concluida);
    if (novo) { mostrarMapa(novo); abrirPainel(false); }
  }, 1000);
}

verEstado().then(carregarFichas);
// a IA demora a carregar: volta a ver o estado de vez em quando
setInterval(verEstado, 10000);
