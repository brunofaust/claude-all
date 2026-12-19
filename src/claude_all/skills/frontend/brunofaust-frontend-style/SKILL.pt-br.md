---
name: brunofaust-frontend-style
description: >-
  Use antes de edições ou revisões de frontend envolvendo componentes React, hooks, estado, testes, segurança do navegador, acessibilidade, desempenho ou animação.
disable-model-invocation: false
user-invocable: true
---

# Guia de Estilo Frontend (resumido)

O equivalente frontend ao `brunofaust-python-style`: **ponto de entrada único** para trabalho com React e navegador, com cada dimensão em sua própria referência. Leia a referência correspondente ANTES de trabalhar profundamente naquela área.

**O minimalismo também se aplica aqui.** O padrão é o componente mais simples que satisfaz o requisito ATUAL — sem abstração especulativa, nenhuma cerimônia de prop-drilling, nenhum wrapper que apenas encaminha.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(o princípio é independente de linguagem; o alvo lá se traduz diretamente para componentes).

**Ordem da solução (do [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de editar, liste todos os lugares que a mudança alcança: chamadores, testes, fixtures, config, exports. Então tome a primeira opção que funcione plenamente: pule o que não foi perguntado (nomeie em uma linha) → reutilize um componente, hook ou padrão da casa já no repo (um componente da casa vence um widget nativo) → a plataforma/navegador ou framework → uma dependência instalada → o mínimo de código novo. Nunca adicione um pacote por algumas linhas. Correções de bugs: faça grep em todos os chamadores e corrija a causa raiz uma vez no componente ou hook compartilhado. Exclusão vence adição; nenhum prop ou variante "para depois"; código movido mantém seus estados de validação, erro e carregamento. Nunca corte validação em limites de confiança, segurança ou acessibilidade. Termine toda resposta com uma linha sobre o que foi pulado ou deixado sem checar.

**Regras do projeto sobressaem ao minimalismo**: esquemas validados em tempo de execução em todos os limites (o equivalente frontend ao Pydantic, por exemplo zod — nunca confie num payload bruto de API), nenhum fallback silencioso ou valores default hardcoded para dados obrigatórios, nenhum singleton de nível de módulo mantendo estado por usuário ou por inquilino (uma instância de servidor reutilizada pode vazar os dados de um inquilino para outro), e todos os gates de qualidade (tsc, eslint, testes, `prek.toml.example`) sempre se aplicam.

## Princípios Core

1. **`useEffect` serve para sincronizar com um sistema EXTERNO** — não estado derivado, não reset-on-prop-change (use `key={id}`), não "executar ao montar". A maioria dos efeitos que você recorre é um bug.
2. **O estado vive no nível mais baixo que funciona** — local → elevar → URL → estado de servidor → contexto → global. Recorrer ao estado global primeiro é o erro arquitetônico mais comum.
3. **Não memoize por padrão** (compilador React 19). Recorra a `useMemo`/`useCallback`/`memo` quando um profiler mostrar um custo real, não antecipadamente.
4. **Nunca renderize HTML não sanitizado**; allowlist todo esquema de URL; sessões em cookies `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Teste comportamento, não implementação** — `getByRole` primeiro, `userEvent` sobre `fireEvent`, mock na camada de rede (MSW), nenhum teste snapshot.
6. **Acessibilidade não é uma passagem posterior** — elementos semânticos, rótulos reais, gerenciamento de foco e caminhos do teclado fazem parte de "feito".

## Tabela de Referências

| Se você está… | Leia |
| --- | --- |
| Escrevendo/revisando componentes e hooks — `useEffect`, localização de estado, estado derivado, fechamentos estáticos, chaves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escrevendo testes de frontend — prioridade de consulta RTL, `userEvent`, MSW, asserções assíncronas, `renderHook`, axe, Playwright, cobertura por camada | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando conteúdo do usuário, lidando com tokens/sessões/env vars, definindo CSP, embarcando scripts de terceiros | [`references/web-security.md`](references/web-security.md) |
| Auditando um arquivo alterado antes de enviar (o checklist de julgamento `/ship` + execução `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuração de hook de referência — um `prek.toml` completo e comentado com higiene de repo + os gates tsc/eslint/prettier/knip/audit que esta skill pressupõe. Copie para a raiz do seu repo **e renomeie para `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Desempenho** — memoização, tamanho do bundle, busca de dados, Server Components, streaming | a skill **`vercel-react-best-practices`** *(vendoriada do Vercel — mantida no lugar para que atualizações upstream continuem fluindo; 75 arquivos de regras sob sua pasta `rules/`)* |
| **Composição** — componentes compostos, render props, provedores de contexto, APIs de componente flexíveis | a skill **`vercel-composition-patterns`** *(vendoriada)* |
| **Animação** — API de Transição de Visualização, `<ViewTransition>`, `addTransitionType`, integração Next.js | a skill **`vercel-react-view-transitions`** *(vendoriada)* |
| **Revisão de Acessibilidade/UX** — checklist de Web Interface Guidelines | a skill **`web-design-guidelines`** *(vendoriada)* |

**Por que quatro são referenciadas, não incorporadas.** Essas skills são **vendoriadas** — mantidas byte-identicas ao upstream para que o `scripts/vendor_sync.py` possa trazer melhorias (o Vercel atualiza ativamente `vercel-react-best-practices` para novas versões do React). Copiar seus corpos aqui bifurcaria-as permanentemente. Elas permanecem instaladas junto a esta skill (declaradas em `claude-all.json`, então instalar esta uma as instala), e esta skill é o ponto de entrada único que roteia para elas.

## Regras Rápidas — o que NÃO fazer

- ❌ `useEffect` para calcular estado derivado → calcule durante a renderização.
- ❌ `useEffect` para resetar estado na mudança de prop → `key={id}`.
- ❌ Índice de `Array` como `key` para uma lista reordenável/filtrável.
- ❌ Recorrer a estado global/contexto antes de tentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` generalizados "para desempenho" sem medição.
- ❌ `dangerouslySetInnerHTML` em algo não sanitizado pelo DOMPurify.
- ❌ Um `href`/`src` bruto de dados do usuário (allowlist o esquema — bloqueie `javascript:`/`data:`).
- ❌ Tokens de sessão em `localStorage`/`sessionStorage`.
- ❌ Uma variável de env não prefixada pelo framework no código do cliente (apenas `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` quando uma consulta de papel/rótulo funciona; `fireEvent` quando `userEvent` funciona.
- ❌ Testes snapshot como asserção primária.
- ❌ Um `<div onClick>` onde um `<button>` pertence.

## Antes de Finalizar um Componente

- [ ] Nenhum `useEffect` que não esteja sincronizando com um sistema externo
- [ ] Estado no nível mais baixo que funciona; nenhum contexto/global prematuro
- [ ] `key`s estáveis e baseados em identidade (nunca índice de array em listas dinâmicas)
- [ ] Nenhuma memoização sem motivo medido
- [ ] Conteúdo do usuário sanitizado; URLs com allowlist de esquema; nenhum token em armazenamento web
- [ ] Elementos semânticos + rótulos; caminho do teclado e foco tratados
- [ ] Testes que afirmam comportamento (consultas de papel, `userEvent`, MSW) — não snapshots
- [ ] Nenhuma abstração especulativa — um wrapper/prop/contexto que não serve a nenhuma necessidade presente é excluído
