---
name: brunofaust-frontend-style
description: >-
  Use antes de edições ou revisões de frontend envolvendo componentes React, hooks, estado, testes, segurança do navegador, acessibilidade, desempenho ou animação.
disable-model-invocation: false
user-invocable: true
---

# Guia de Estilo Frontend (resumido)

O equivalente em frontend ao `brunofaust-python-style`: **um ponto de entrada** para trabalho com React e navegador,
com cada dimensão em sua própria referência. Leia a referência correspondente ANTES de trabalhar profundamente nessa área.

**O minimalismo também se aplica aqui.** O padrão é o componente mais simples que satisfaz o REQUISITO ATUAL — nenhuma abstração especulativa, nenhuma cerimônia de prop-drilling, nenhum wrapper que apenas encaminha.

→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(o princípio é independente de linguagem; as formas alvo lá se traduzem diretamente para componentes).

## Princípios Fundamentais

1. **`useEffect` é para sincronizar com um sistema EXTERNO** — não estado derivado, não
   reset-on-prop-change (use `key={id}`), não "run on mount". A maioria dos efeitos que você alcança é um bug.
2. **O estado vive no nível mais baixo que funciona** — local → levantar → URL → estado do servidor → contexto →
   global. Alcançar o estado global primeiro é o erro arquitetônico mais comum.
3. **Não memoize por padrão** (compilador do React 19). Recorra a `useMemo`/`useCallback`/`memo` quando um
   profiler mostrar um custo real, não antecipadamente.
4. **Nunca renderize HTML não sanitizado**; allowlist de esquema para cada URL; sessões em cookies `HttpOnly; Secure;
   SameSite`, nunca `localStorage`.
5. **Teste comportamento, não implementação** — `getByRole` primeiro, `userEvent` sobre `fireEvent`, mock na
   camada de rede (MSW), nenhum teste de snapshot.
6. **Acessibilidade não é uma etapa posterior** — elementos semânticos, rótulos reais, gerenciamento de foco e
   caminhos de teclado fazem parte de "feito".

## Tabela de Referências

| Se você está… | Leia |
| --- | --- |
| Escrevendo/revisando componentes e hooks — `useEffect`, localização de estado, estado derivado, closures obsoletos, chaves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escrevendo testes de frontend — prioridade de consulta RTL, `userEvent`, MSW, asserções assíncronas, `renderHook`, axe, Playwright, cobertura por camada | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando conteúdo do usuário, lidando com tokens/sessões/env vars, definindo um CSP, incorporando scripts de terceiros | [`references/web-security.md`](references/web-security.md) |
| Auditoria de um arquivo alterado antes de enviar (a lista de verificação de julgamento `/ship` + `/ship-pr` executa) | [`references/audit.md`](references/audit.md) |
| Configuração de hook de referência — um `prek.toml` completo e comentado wireando higiene de repositório + os portões tsc/eslint/prettier/knip/audit que este skill assume estarem em execução. Copie-o para a raiz do seu repositório **e renomeie-o para `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Performance** — memoização, tamanho do bundle, busca de dados, Server Components, streaming | a skill **`vercel-react-best-practices`** *(vendida do Vercel — mantida no lugar para que atualizações upstream continuem fluindo; 75 arquivos de regras sob seu `rules/`)* |
| **Composição** — componentes compostos, render props, provedores de contexto, APIs flexíveis de componentes | a skill **`vercel-composition-patterns`** *(vendida)* |
| **Animação** — a View Transition API, `<ViewTransition>`, `addTransitionType`, integração Next.js | a skill **`vercel-react-view-transitions`** *(vendida)* |
| **Revisão de Acessibilidade / UX** — a lista de verificação de Diretrizes de Interface Web | a skill **`web-design-guidelines`** *(vendida)* |

**Por que quatro são referenciados, não dobrados.** Essas skills são **vendidas** — mantidas byte-identicas ao
upstream para que o `scripts/vendor_sync.py` possa trazer melhorias (o Vercel atualiza ativamente o
`vercel-react-best-practices` para novas versões do React). Copiar seus corpos aqui bifurcaria elas permanentemente.
Elas permanecem instaladas junto com esta skill (declaradas em `claude-all.json`, então instalar esta uma
instala elas), e esta skill é o único ponto de entrada que direciona para elas.

## Regras Rápidas — o que NÃO fazer

- ❌ `useEffect` para calcular estado derivado → calcule durante a renderização.
- ❌ `useEffect` para redefinir estado em mudança de prop → `key={id}`.
- ❌ Índice de array `index` como `key` para uma lista reordenável/filtrable.
- ❌ Alcançar estado de contexto/global antes de tentar local + levantar.
- ❌ `useMemo`/`useCallback`/`memo` generalizados "para desempenho" sem medição.
- ❌ `dangerouslySetInnerHTML` em qualquer coisa não sanitizada pelo DOMPurify.
- ❌ Um `href`/`src` bruto de dados do usuário (allowlist do esquema — bloqueie `javascript:`/`data:`).
- ❌ Tokens de sessão em `localStorage`/`sessionStorage`.
- ❌ Uma variável de ambiente não prefixada por framework em código do cliente (apenas `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` quando uma consulta de papel/rótulo funciona; `fireEvent` quando `userEvent` funciona.
- ❌ Testes de snapshot como a afirmação primária.
- ❌ Um `<div onClick>` onde um `<button>` pertence.

## Antes de Finalizar um Componente

- [ ] Nenhum `useEffect` que não está sincronizando com um sistema externo
- [ ] Estado no nível mais baixo que funciona; nenhum contexto/global prematuro
- [ ] `key`s estáveis e baseados em identidade (nunca índice de array em listas dinâmicas)
- [ ] Nenhuma memoização sem uma razão medida
- [ ] Conteúdo do usuário sanitizado; URLs allowlistadas de esquema; nenhum token em armazenamento web
- [ ] Elementos semânticos + rótulos; caminho de teclado e foco tratados
- [ ] Testes que afirmam comportamento (consultas de papel, `userEvent`, MSW) — não snapshots
- [ ] Nenhuma abstração especulativa — um wrapper/prop/contexto que não serve a nenhuma necessidade presente é deletado
