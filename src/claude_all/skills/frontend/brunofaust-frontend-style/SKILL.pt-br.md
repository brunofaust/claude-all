---
name: brunofaust-frontend-style
description: >-
  Use antes de edições ou revisões de frontend envolvendo componentes React, hooks, estado, testes, segurança do navegador, acessibilidade, desempenho ou animação.
disable-model-invocation: false
user-invocable: true
---

# Guia de Estilo Frontend (condensado)

O contraparte frontend do `brunofaust-python-style`: **um único ponto de entrada** para trabalho com React e navegador,
com cada dimensão em sua própria referência. Leia a referência correspondente ANTES de fazer trabalho profundo naquela área.

**O minimalismo se aplica aqui também.** O padrão é o componente mais simples que satisfaz o REQUISITO ATUAL —
sem abstração especulativa, sem cerimônia de prop-drilling, sem wrapper que apenas encaminha.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(o princípio é independente de linguagem; as formas alvo lá se traduzem diretamente para componentes).

## Princípios fundamentais

1. **`useEffect` é para sincronizar com um sistema EXTERNO** — não estado derivado, não
   reset-on-prop-change (use `key={id}`), não "executar ao montar". A maioria dos efeitos que você recorre é um bug.
2. **O estado vive no nível mais baixo que funciona** — local → elevar → URL → estado do servidor → contexto →
   global. Recorrer ao estado global primeiro é o erro arquitetônico mais comum.
3. **Não memoize por padrão** (compilador do React 19). Recorra a `useMemo`/`useCallback`/`memo` quando um
   profiler mostrar um custo real, não antecipadamente.
4. **Nunca renderize HTML não sanitizado**; permita em lista de permissões todo URL; sessões em cookies
   `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Teste comportamento, não implementação** — `getByRole` primeiro, `userEvent` sobre `fireEvent`, simule na
   camada de rede (MSW), sem testes de snapshot.
6. **Acessibilidade não é uma passagem posterior** — elementos semânticos, rótulos reais, gerenciamento de foco e
   caminhos de teclado fazem parte de "feito".

## Tabela de referências

| Se você está… | Leia |
| --- | --- |
| Escrevendo/revisando componentes e hooks — `useEffect`, localização de estado, estado derivado, fechamentos obsoletos, chaves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escrevendo testes de frontend — prioridade de consulta RTL, `userEvent`, MSW, asserções assíncronas, `renderHook`, axe, Playwright, cobertura por camada | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando conteúdo do usuário, lidando com tokens/sessões/variáveis de ambiente, definindo um CSP, incorporando scripts de terceiros | [`references/web-security.md`](references/web-security.md) |
| Auditando um arquivo alterado antes de enviar (a lista de verificação de julgamento `/ship` + `/ship-pr` executa) | [`references/audit.md`](references/audit.md) |
| Configuração de hook de referência — um `prek.toml` completo e comentado com higiene de repositório + as portas tsc/eslint/prettier/knip/audit que esta habilidade assume estarem rodando. Copie para a raiz do seu repositório **e renomeie para `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Desempenho** — memoização, tamanho do pacote, busca de dados, Componentes de Servidor, streaming | a habilidade **`vercel-react-best-practices`** *(vendida do Vercel — mantida no lugar para que atualizações upstream continuem fluindo; 75 arquivos de regras sob seu `rules/`)* |
| **Composição** — componentes compostos, props de renderização, provedores de contexto, APIs flexíveis de componentes | a habilidade **`vercel-composition-patterns`** *(vendida)* |
| **Animação** — API de Transição de Visualização, `<ViewTransition>`, `addTransitionType`, integração Next.js | a habilidade **`vercel-react-view-transitions`** *(vendida)* |
| **Revisão de Acessibilidade / UX** — a lista de verificação de Diretrizes de Interface da Web | a habilidade **`web-design-guidelines`** *(vendida)* |

**Por que quatro são referenciados, não dobrados.** Essas habilidades são **vendidas** — mantidas byte-iguais ao
upstream para que `scripts/vendor_sync.py` possa trazer melhorias (o Vercel atualiza ativamente
`vercel-react-best-practices` para novas versões do React). Copiar seus corpos aqui as bifurcaria permanentemente.
Elas permanecem instaladas ao lado desta habilidade (declaradas em `claude-all.json`, então instalar esta uma
instala elas), e esta habilidade é o único ponto de entrada que as roteia.

## Regras rápidas — o que NÃO fazer

- ❌ `useEffect` para calcular estado derivado → calcule durante a renderização.
- ❌ `useEffect` para redefinir estado na mudança de prop → `key={id}`.
- ❌ Índice de array `index` como `key` para uma lista reordenável/filtrável.
- ❌ Recorrer a estado global/contexto antes de tentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` abrangentes "para desempenho" sem medição.
- ❌ `dangerouslySetInnerHTML` em qualquer coisa não sanitizada pelo DOMPurify.
- ❌ Um `href`/`src` bruto de dados do usuário (permita o esquema — bloqueie `javascript:`/`data:`).
- ❌ Tokens de sessão em `localStorage`/`sessionStorage`.
- ❌ Uma variável de ambiente não prefixada pelo framework em código do cliente (apenas `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` quando uma consulta de papel/rótulo funciona; `fireEvent` quando `userEvent` funciona.
- ❌ Testes de snapshot como asserção primária.
- ❌ Um `<div onClick>` onde um `<button>` pertence.

## Antes de finalizar um componente

- [ ] Nenhum `useEffect` que não esteja sincronizando com um sistema externo
- [ ] Estado no nível mais baixo que funciona; nenhum contexto/global prematuro
- [ ] `key`s estáveis e baseados em identidade (nunca índice de array em listas dinâmicas)
- [ ] Nenhuma memoização sem uma razão medida
- [ ] Conteúdo do usuário sanitizado; URLs permitidos por esquema; nenhum token em armazenamento web
- [ ] Elementos semânticos + rótulos; caminho de teclado e foco tratados
- [ ] Testes que afirmam comportamento (consultas de papel, `userEvent`, MSW) — não snapshots
- [ ] Nenhuma abstração especulativa — um wrapper/prop/contexto que serve a nenhuma necessidade presente é deletado
