---
name: brunofaust-frontend-style
description: >-
  Use antes de edições ou revisões de frontend envolvendo componentes React, hooks, estado, testes, segurança do navegador, acessibilidade, performance ou animação.
disable-model-invocation: false
user-invocable: true
---

# Guia de Estilo Frontend (condensado)

O equivalente de frontend ao `brunofaust-python-style`: **um único ponto de entrada** para trabalho com React e navegador,
com cada dimensão em sua própria referência. Leia a referência correspondente ANTES de trabalho profundo naquela área.

**Minimalismo também se aplica aqui.** O padrão é o componente mais simples que satisfaz o requisito ATUAL —
sem abstração especulativa, sem cerimônia de prop-drilling, sem wrapper que apenas repassa.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(o princípio é agnóstico a linguagem; as formas-alvo lá se traduzem diretamente para componentes).

**Ordem de solução (do [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes
de editar, liste todo lugar que a mudança alcança: chamadores, testes, fixtures, config, exports. Então pegue
a primeira opção que funcione completamente: pule o que não foi pedido (nomeie em uma linha) → reutilize um
componente, hook ou padrão já no repositório (um componente da casa vence um widget nativo) → a
plataforma/navegador ou framework → uma dependência instalada → o mínimo de código novo. Nunca adicione um
pacote para poucas linhas. Correções de bugs: grep em todo chamador e corrija a causa raiz uma vez no
componente ou hook compartilhado. Deleção vence adição; sem props ou variantes "para depois"; código movido
mantém sua validação, erro e estados de loading. Nunca corte validação em fronteiras de confiança, segurança ou
acessibilidade. Termine cada resposta com uma linha sobre o que foi pulado ou deixado sem verificação.

**Regras do projeto sobrepõem minimalismo**: schemas validados em runtime em toda fronteira (o equivalente
frontend do Pydantic, ex. zod — nunca confie em payload bruto de API), sem fallbacks silenciosos ou
valores padrão hardcoded para dados obrigatórios, sem singletons em nível de módulo mantendo estado
por-usuário ou por-tenant (uma instância de servidor reutilizada pode vazar dados de um tenant para outro),
e todo quality gate (tsc, eslint, testes, `prek.toml.example`) sempre se aplica.

## Princípios fundamentais

1. **`useEffect` é para sincronizar com um sistema EXTERNO** — não estado derivado, não
   reset-em-mudança-de-prop (use `key={id}`), não "rodar no mount". A maioria dos effects que você busca é um bug.
2. **Estado vive no nível mais baixo que funciona** — local → elevar → URL → server-state → context →
   global. Buscar estado global primeiro é o erro arquitetural mais comum.
3. **Não memoize por padrão** (compilador React 19). Procure `useMemo`/`useCallback`/`memo` quando um
   profiler mostrar custo real, não preventivamente.
4. **Nunca renderize HTML não sanitizado**; allowlist de esquema em toda URL; sessões em cookies
   `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Teste comportamento, não implementação** — `getByRole` primeiro, `userEvent` sobre `fireEvent`, mock na
   camada de rede (MSW), sem testes de snapshot.
6. **Acessibilidade não é uma passagem posterior** — elementos semânticos, labels reais, gerenciamento de foco, e
   caminhos de teclado são parte do "pronto".

## Tabela de referências

| Se você está… | Leia |
| --- | --- |
| Escrevendo/revisando componentes & hooks — `useEffect`, localização de estado, estado derivado, closures stale, keys, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escrevendo testes de frontend — prioridade de query RTL, `userEvent`, MSW, asserções assíncronas, `renderHook`, axe, Playwright, cobertura por camada | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando conteúdo de usuário, lidando com tokens/sessões/env vars, definindo CSP, embarcando scripts de terceiros | [`references/web-security.md`](references/web-security.md) |
| Auditando um arquivo alterado antes do ship (o checklist de julgamento `/ship` + `/ship-pr` rodam) | [`references/audit.md`](references/audit.md) |
| Config de hook de referência — um `prek.toml` completo e comentado conectando higiene do repo + os gates tsc/eslint/prettier/knip/audit que esta skill assume rodando. Copie para a raiz do seu repo **e renomeie para `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Performance** — memoização, bundle size, data fetching, Server Components, streaming | a skill **`vercel-react-best-practices`** *(vendored da Vercel — mantida no lugar para atualizações upstream continuarem fluindo; 75 arquivos de regra sob seu `rules/`)* |
| **Composição** — compound components, render props, context providers, APIs de componente flexíveis | a skill **`vercel-composition-patterns`** *(vendored)* |
| **Animação** — View Transition API, `<ViewTransition>`, `addTransitionType`, integração Next.js | a skill **`vercel-react-view-transitions`** *(vendored)* |
| **Revisão Acessibilidade / UX** — checklist Web Interface Guidelines | a skill **`web-design-guidelines`** *(vendored)* |

**Por que quatro são referenciadas, não incorporadas.** Essas skills são **vendored** — mantidas byte-identical a
upstream para que `scripts/vendor_sync.py` possa puxar melhorias (Vercel atualiza ativamente
`vercel-react-best-practices` para novas versões do React). Copiar seus corpos aqui faria fork permanente.
Elas ficam instaladas junto com esta skill (declaradas em `claude-all.json`, então instalar esta
instala elas), e esta skill é o ponto de entrada único que roteia para elas.

## Regras rápidas — o que NÃO fazer

- ❌ `useEffect` para computar estado derivado → compute durante render.
- ❌ `useEffect` para resetar estado em mudança de prop → `key={id}`.
- ❌ Array `index` como `key` para lista reordenável/filtrável.
- ❌ Buscar context/estado global antes de tentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` em branco "para performance" sem medição.
- ❌ `dangerouslySetInnerHTML` em qualquer coisa não sanitizada por DOMPurify.
- ❌ Um `href`/`src` bruto de dados de usuário (allowlist do esquema — bloqueie `javascript:`/`data:`).
- ❌ Tokens de sessão em `localStorage`/`sessionStorage`.
- ❌ Variável de env não prefixada pelo framework em código cliente (apenas `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` quando query de role/label funciona; `fireEvent` quando `userEvent` funciona.
- ❌ Testes de snapshot como asserção primária.
- ❌ Um `<div onClick>` onde um `<button>` pertence.

## Antes de finalizar um componente

- [ ] Nenhum `useEffect` que não esteja sincronizando com sistema externo
- [ ] Estado no nível mais baixo que funciona; sem context/global prematuro
- [ ] `key`s estáveis, baseadas em identidade (nunca array index em listas dinâmicas)
- [ ] Sem memoização sem motivo medido
- [ ] Conteúdo de usuário sanitizado; URLs com allowlist de esquema; sem token em web storage
- [ ] Elementos semânticos + labels; caminho de teclado e foco tratados
- [ ] Testes asserindo comportamento (role queries, `userEvent`, MSW) — não snapshots
- [ ] Sem abstração especulativa — um wrapper/prop/context que não serve necessidade presente é deletado
