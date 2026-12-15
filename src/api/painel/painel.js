"use strict";

const moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "GBP" });
const quando = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" });
const dia = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short" });
const pct = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2, signDisplay: "exceptZero" });
const $ = (id) => document.getElementById(id);
let grafico;

async function api(caminho) {
  const resposta = await fetch(caminho);
  if (!resposta.ok) throw new Error(`${caminho}: ${resposta.status}`);
  return resposta.json();
}

/** Cria um elemento; textos entram como texto (nada de innerHTML com dado coletado). */
function el(tag, props = {}, ...filhos) {
  const no = Object.assign(document.createElement(tag), props);
  no.append(...filhos.filter((f) => f !== null && f !== undefined));
  return no;
}

function cartao(rotulo, ...conteudo) {
  return el("div", { className: "cartao" }, el("span", { className: "rotulo", textContent: rotulo }), ...conteudo);
}

async function carregarResumo() {
  const [livros, citacoes, coletas] = await Promise.all([
    api("/livros?por_pagina=1"),
    api("/citacoes?por_pagina=1"),
    api("/coletas?limite=20"),
  ]);
  const cartoes = [
    cartao("Livros", el("span", { className: "numero", textContent: livros.total })),
    cartao("Citações", el("span", { className: "numero", textContent: citacoes.total })),
  ];
  for (const fonte of ["livros", "citacoes"]) {
    const c = coletas.find((x) => x.fonte === fonte);
    const nome = fonte === "livros" ? "livros" : "citações";
    cartoes.push(
      c
        ? cartao(
            `Última coleta de ${nome}`,
            el("span", { className: `selo ${c.status}`, textContent: c.status }),
            el("span", { textContent: quando.format(new Date(c.inicio)) }),
            el("span", {
              className: "sutil",
              textContent: `${c.novos} novos · ${c.atualizados} atualizados · ${c.precos_alterados} preços alterados · ${c.erros} erros`,
            }),
          )
        : cartao(`Última coleta de ${nome}`, el("span", { className: "sutil", textContent: "Nenhuma coleta ainda." })),
    );
  }
  $("cartoes").replaceChildren(...cartoes);
}

async function mostrarLivro(id) {
  const livro = await api(`/livros/${id}`);
  const pontos = [...livro.historico, { preco: livro.preco_atual, coletado_em: new Date().toISOString() }];
  const mudancas = livro.historico.length - 1;
  $("livro-info").replaceChildren(
    el("strong", { textContent: livro.titulo }),
    ` · ${livro.categoria} · ${moeda.format(livro.preco_atual)} hoje · `,
    mudancas === 1 ? "1 mudança de preço" : `${mudancas} mudanças de preço`,
  );
  const cor = getComputedStyle(document.documentElement);
  grafico?.destroy();
  grafico = new Chart($("grafico"), {
    type: "line",
    data: {
      labels: pontos.map((p, i) => (i === pontos.length - 1 ? "hoje" : dia.format(new Date(p.coletado_em)))),
      datasets: [
        {
          label: "Preço",
          data: pontos.map((p) => Number(p.preco)),
          stepped: true,
          fill: true,
          borderColor: cor.getPropertyValue("--verde"),
          backgroundColor: cor.getPropertyValue("--verde-claro"),
          pointRadius: 3,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { intersect: false, axis: "x" },
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: (ctx) => moeda.format(ctx.parsed.y) } },
      },
      scales: { y: { ticks: { callback: (valor) => moeda.format(valor) } } },
    },
  });
}

function tabela(titulo, itens, classe) {
  const linhas = itens.map((v) =>
    el(
      "tr",
      {},
      el("td", {}, el("button", { type: "button", textContent: v.titulo, onclick: () => mostrarLivro(v.livro_id) })),
      el("td", { textContent: moeda.format(v.preco_inicial) }),
      el("td", { textContent: moeda.format(v.preco_atual) }),
      el("td", { className: classe, textContent: `${pct.format(v.percentual)}%` }),
    ),
  );
  const cabecalho = el("tr", {}, ...["Livro", "Antes", "Agora", "Variação"].map((t) => el("th", { scope: "col", textContent: t })));
  return el(
    "div",
    { className: "cartao" },
    linhas.length
      ? el("table", {}, el("caption", { textContent: titulo }), el("thead", {}, cabecalho), el("tbody", {}, ...linhas))
      : el("p", {}, el("strong", { textContent: titulo }), el("br"), el("span", { className: "vazio", textContent: "Nenhuma no período." })),
  );
}

async function carregarVariacoes() {
  const dias = $("dias").value;
  const v = await api(`/precos/variacoes?dias=${dias}&limite=10`);
  const blocos = [tabela("Maiores altas", v.altas, "alta"), tabela("Maiores quedas", v.quedas, "queda")];
  if (!v.altas.length && !v.quedas.length) {
    blocos.push(
      el("p", {
        className: "sutil",
        textContent:
          "Os sites de treino quase não mudam preços; as variações aparecem aqui quando uma coleta encontra um preço diferente do anterior.",
      }),
    );
  }
  $("variacoes").replaceChildren(...blocos);
  return v;
}

let espera;
$("busca").addEventListener("input", (evento) => {
  clearTimeout(espera);
  const termo = evento.target.value.trim();
  if (termo.length < 2) return $("resultados").replaceChildren();
  espera = setTimeout(async () => {
    const pagina = await api(`/livros?busca=${encodeURIComponent(termo)}&por_pagina=8`);
    const itens = pagina.itens.map((livro) =>
      el(
        "li",
        {},
        el("button", {
          type: "button",
          textContent: livro.titulo,
          onclick: () => {
            $("resultados").replaceChildren();
            $("busca").value = livro.titulo;
            mostrarLivro(livro.id);
          },
        }),
      ),
    );
    $("resultados").replaceChildren(...(itens.length ? itens : [el("li", { className: "vazio", textContent: "Nada encontrado." })]));
  }, 250);
});
$("dias").addEventListener("change", carregarVariacoes);

async function iniciar() {
  const [, variacoes] = await Promise.all([carregarResumo(), carregarVariacoes()]);
  const destaque = variacoes.altas[0] ?? variacoes.quedas[0];
  const primeiro = destaque ? destaque.livro_id : (await api("/livros?por_pagina=1")).itens[0]?.id;
  if (primeiro) await mostrarLivro(primeiro);
}

iniciar().catch((erro) => {
  console.error(erro);
  $("cartoes").replaceChildren(el("p", { className: "sutil", textContent: "Não foi possível carregar os dados agora." }));
});
