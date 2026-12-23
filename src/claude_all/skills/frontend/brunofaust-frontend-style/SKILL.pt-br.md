---
name: brunofaust-frontend-style
description: >-
  Use antes de edições ou revisões de frontend envolvendo componentes React, hooks, estado, testes, segurança do navegador, acessibilidade, desempenho ou animação.
disable-model-invocation: false
user-invocable: true
---

# Guia de Estilo Frontend (condensado)

O contraparte frontend do `brunofaust-python-style`: **um único ponto de entrada** para trabalho com React e navegador, com cada dimensão em sua própria referência. Leia a referência correspondente ANTES do trabalho profundo naquela área.

**Minimalismo se aplica aqui também.** O padrão é o componente mais simples que satisfaz o REQUISITO ATUAL — nenhuma abstração especulativa, nenhuma cerimônia de prop-drilling, nenhum wrapper que apenas encaminha.

→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(o princípio é independente de linguagem; o alvo lá se traduz diretamente para componentes).

**Ordem da solução (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de editar, liste todos os lugares que a mudança alcança: chamadores, testes, fixtures, config, exports. Então tome a primeira opção que funcione completamente: pule o que não foi perguntado (nomeie em uma linha) → reutilize um componente, hook ou padrão da casa já no repo (um componente da casa vence um widget nativo) → a plataforma/navegador ou framework → uma dependência instalada → o mínimo de código novo. Nunca adicione um pacote para algumas linhas. Correções de bugs: grep em todos os chamadores e corrija a causa raiz uma vez no componente ou hook compartilhado. Exclusão vence adição; nenhum prop ou variante "para depois"; código movido mantém seus estados de validação, erro e carregamento. Nunca corte validação em limites de confiança, segurança ou acessibilidade. Termine cada resposta com uma linha sobre o que foi pulado ou deixado sem checar.

**Regras do projeto sobrescrevem o minimalismo**: schemas validados em tempo de execução em todo limite (o equivalente frontend do Pydantic, e.g. zod — nunca confie em um payload de API bruto), nenhum fallback silencioso ou valores default hardcoded para dados obrigatórios, nenhum singleton de nível de módulo segurando estado por usuário ou por inquilino (uma instância de servidor reutilizada pode vazar os dados de um inquilino para outro), e todo gate de qualidade (tsc, eslint, testes, `prek.toml.example`) sempre se aplica.

## Princípios Core

1. **`useEffect` é para sincronizar com um sistema EXTERNO** — não estado derivado, não reset-on-prop-change (use `key={id}`), não "executar no mount". A maioria dos efeitos que você alcança são um bug.
2. **O estado vive no nível mais baixo que funciona** — local → elevar → URL → estado do servidor → contexto → global. Alcançar estado global primeiro é o erro arquitetônico mais comum.
3. **Não memoize por padrão** (React 19 compiler). Recorra a `useMemo`/`useCallback`/`memo` quando um profiler mostrar um custo real, não preventivamente.
4. **Nunca renderize HTML não sanitizado**; permita URLs por allowlist de esquema; sessões em cookies `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Teste comportamento, não implementação** — `getByRole` primeiro, `userEvent` sobre `fireEvent`, simule na camada de rede (MSW), nenhum teste de snapshot.
6. **Acessibilidade não é uma passagem posterior** — elementos semânticos, labels reais, gerenciamento de foco, e caminhos de teclado fazem parte de "feito".

## Tabela de Referências

| Se você está… | Leia |
| --- | --- |
| Escrevendo/revisando componentes & hooks — `useEffect`, localização de estado, estado derivado, fechamentos estaleiros, chaves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escrevendo testes de frontend — prioridade de consulta RTL, `userEvent`, MSW, asserções assíncronas, `renderHook`, axe, Playwright, cobertura por camada | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando conteúdo do usuário, lidando com tokens/sessões/vars de ambiente, definindo um CSP, incorporando scripts de terceiros | [`references/web-security.md`](references/web-security.md) |
| Auditoria de um arquivo alterado antes de enviar (a lista de verificação de julgamento `/ship` + `/ship-pr` roda) | [`references/audit.md`](references/audit.md) |
| Config de hook de referência — um `prek.toml` completo e comentado wireando higiene de repo + os gates tsc/eslint/prettier/knip/audit que esta skill pressupõe que estejam rodando. Copie para a raiz do seu repo **e renomeie para `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Desempenho** — memoização, tamanho do bundle, busca de dados, Server Components, streaming | a skill **`vercel-react-best-practices`** *(vendida do Vercel — mantida no lugar para que atualizações do upstream continuem fluindo; 75 arquivos de regras sob seu `rules/`)* |
| **Composição** — componentes compostos, render props, provedores de contexto, APIs de componentes flexíveis | a skill **`vercel-composition-patterns`** *(vendida)* |
| **Animação** — a View Transition API, `<ViewTransition>`, `addTransitionType`, integração Next.js | a skill **`vercel-react-view-transitions`** *(vendida)* |
| **Revisão de Acessibilidade / UX** — a lista de verificação de Diretrizes de Interface Web | a skill **`web-design-guidelines`** *(vendida)* |

**Por que quatro são referenciados, não dobrados.** Essas skills são **vendidas** — mantidas byte-identicas ao upstream para que `scripts/vendor_sync.py` possa trazer melhorias (o Vercel atualiza ativamente `vercel-react-best-practices` para novas versões do React). Copiar seus corpos aqui as bifurcaria permanentemente. Elas permanecem instaladas ao lado desta skill (declaradas em `claude-all.json`, então instalar esta uma as instala), e esta skill é o único ponto de entrada que as roteia.

## Regras Rápidas — o que NÃO fazer

- ❌ `useEffect` para computar estado derivado → computar durante o render.
- ❌ `useEffect` para resetar estado na mudança de prop → `key={id}`.
- ❌ Índice de array `index` como `key` para uma lista reordenável/filtrável.
- ❌ Alcançar estado global/contexto antes de tentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` "para performance" sem medição.
- ❌ `dangerouslySetInnerHTML` em algo não sanitizado pelo DOMPurify.
- ❌ Um `href`/`src` bruto de dados do usuário (allowlist do esquema — bloqueie `javascript:`/`data:`).
- ❌ Tokens de sessão em `localStorage`/`sessionStorage`.
- ❌ Uma variável de ambiente não prefixada pelo framework em código do cliente (apenas `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` quando uma consulta de papel/label funciona; `fireEvent` quando `userEvent` funciona.
- ❌ Testes de snapshot como a asserção primária.
- ❌ Um `<div onClick>` onde um `<button>` pertence.

## Antes de Finalizar um Componente

- [ ] Nenhum `useEffect` que não esteja sincronizando com um sistema externo
- [ ] Estado no nível mais baixo que funciona; nenhum contexto/global prematuro
- [ ] `key`s estáveis e baseados em identidade (nunca índice de array em listas dinâmicas)
- [ ] Nenhuma memoização sem uma razão medida
- [ ] Conteúdo do usuário sanitizado; URLs allowlistadas por esquema; nenhum token em armazenamento web
- [ ] Elementos semânticos + labels; caminho de teclado e foco tratados
- [ ] Testes que afirmam comportamento (consultas de papel, `userEvent`, MSW) — não snapshots
- [ ] Nenhuma abstração especulativa — um wrapper/prop/contexto que serve a nenhuma necessidade presente é deletado
