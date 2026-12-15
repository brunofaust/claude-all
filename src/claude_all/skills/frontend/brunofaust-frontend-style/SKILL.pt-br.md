---
name: brunofaust-frontend-style
description: >-
  Use antes de edições ou revisões no frontend envolvendo componentes React, hooks, estado, testes, segurança do navegador, acessibilidade, desempenho ou animação.
disable-model-invocation: false
user-invocable: true
---

# Guia de estilo de frontend (condensado)

O equivalente no frontend de `brunofaust-python-style`: **um único ponto de entrada** para trabalho com React e no navegador,
com cada dimensão em sua própria referência. Leia a referência correspondente ANTES do trabalho aprofundado naquela área.

**O minimalismo também vale aqui.** O padrão é o componente mais simples que satisfaça a necessidade ATUAL
— nada de abstração especulativa, cerimônia de prop-drilling ou wrapper que apenas repassa.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(o princípio é independente da linguagem; os formatos alvo lá se traduzem diretamente em componentes).

**Ordem das soluções (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de
editar, liste todos os lugares que a mudança atinge: chamadores, testes, fixtures, configuração, exports. Depois use
a primeira opção que funcione por completo: pule o que não foi pedido (diga isso em uma linha) → reutilize um componente
da casa, hook ou padrão já existente no repositório (um componente da casa vale mais que um widget nativo) → a
plataforma/navegador ou o framework → uma dependência instalada → o mínimo de código novo. Nunca adicione um
pacote por algumas linhas. Correções de bugs: busque todos os chamadores e corrija a causa raiz uma vez no componente
compartilhado ou no hook. Apagar vale mais que adicionar; nada de props ou variantes "para depois"; o código movido mantém seus
estados de validação, erro e carregamento. Nunca corte validação em fronteiras de confiança, segurança ou
acessibilidade. Termine cada resposta com uma linha sobre o que foi pulado ou não verificado.

**As regras do projeto prevalecem sobre o minimalismo**: schemas validados em tempo de execução em cada fronteira (o equivalente no frontend
do Pydantic, ex. zod — nunca confie em um payload cru da API), nada de fallbacks silenciosos ou
valores padrão hardcoded para dados obrigatórios, nada de singletons em nível de módulo guardando estado por usuário ou
por tenant (uma instância de servidor reutilizada pode vazar os dados de um tenant para outro), e cada gate de qualidade (tsc, eslint, testes, `prek.toml.example`) sempre se aplica.

## Princípios centrais

1. **`useEffect` serve para sincronizar com um sistema EXTERNO** — não para estado derivado, não para
   reset ao mudar uma prop (use `key={id}`), não para "rodar ao montar". A maioria dos effects que você busca é um bug.
2. **O estado mora no nível mais baixo que funcione** — local → elevar → URL → estado do servidor → contexto →
   global. Buscar o estado global primeiro é o erro arquitetural mais comum.
3. **Não memorize por padrão** (compilador do React 19). Recorra a `useMemo`/`useCallback`/`memo` quando um
   profiler mostrar um custo real, não preventivamente.
4. **Nunca renderize HTML sem sanitização**; aplique allowlist de esquema em cada URL; sessões em cookies `HttpOnly; Secure;
   SameSite`, nunca em `localStorage`.
5. **Teste comportamento, não implementação** — `getByRole` primeiro, `userEvent` em vez de `fireEvent`, mock na
   camada de rede (MSW), nada de testes de snapshot.
6. **Acessibilidade não é uma etapa posterior** — elementos semânticos, rótulos reais, gerenciamento de foco e
   caminhos de teclado fazem parte do "pronto".

## Tabela de referências

| Se você está… | Leia |
| --- | --- |
| Escrevendo/revisando componentes e hooks — `useEffect`, localização do estado, estado derivado, stale closures, chaves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escrevendo testes de frontend — prioridade de consultas do RTL, `userEvent`, MSW, asserções assíncronas, `renderHook`, axe, Playwright, cobertura por camada | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando conteúdo do usuário, lidando com tokens/sessões/variáveis de ambiente, configurando uma CSP, incorporando scripts de terceiros | [`references/web-security.md`](references/web-security.md) |
| Auditando um arquivo alterado antes de enviar (a checklist de julgamento que `/ship` + `/ship-pr` executam) | [`references/audit.md`](references/audit.md) |
| Configuração de referência de hook — um `prek.toml` completo e comentado ligando higiene do repositório + os gates tsc/eslint/prettier/knip/audit que esta skill pressupõe em execução. Copie para a raiz do seu repositório **e renomeie para `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Desempenho** — memoização, tamanho do bundle, busca de dados, Server Components, streaming | a skill **`vercel-react-best-practices`** *(vendored da Vercel — mantida no lugar para as atualizações upstream continuarem chegando; 75 arquivos de regras em seu `rules/`)* |
| **Composição** — componentes compostos, render props, provedores de contexto, APIs de componentes flexíveis | a skill **`vercel-composition-patterns`** *(vendored)* |
| **Animação** — a View Transition API, `<ViewTransition>`, `addTransitionType`, integração com Next.js | a skill **`vercel-react-view-transitions`** *(vendored)* |
| **Revisão de acessibilidade / UX** — a checklist Web Interface Guidelines | a skill **`web-design-guidelines`** *(vendored)* |

**Por que quatro são referenciados, e não embutidos.** Essas skills são **vendored** — mantidas byte a byte idênticas
ao upstream para que `scripts/vendor_sync.py` possa trazer melhorias (a Vercel atualiza ativamente
`vercel-react-best-practices` para novas versões do React). Copiar os corpos delas para cá as bifurcaria permanentemente.
Elas permanecem instaladas ao lado desta skill (declaradas em `claude-all.json`, então instalar esta instala
elas), e esta skill é o ponto de entrada único que encaminha para elas.

## Regras rápidas — o que NÃO fazer

- ❌ `useEffect` para computar estado derivado → compute durante a renderização.
- ❌ `useEffect` para resetar estado ao mudar uma prop → `key={id}`.
- ❌ `index` do array como `key` em uma lista reordenável/filtrável.
- ❌ Buscar contexto/estado global antes de tentar estado local + elevação.
- ❌ `useMemo`/`useCallback`/`memo` genéricos "para desempenho" sem medição.
- ❌ `dangerouslySetInnerHTML` em qualquer coisa que não tenha passado pela sanitização do DOMPurify.
- ❌ Um `href`/`src` cru vindo de dados do usuário (aplique allowlist ao esquema — bloqueie `javascript:`/`data:`).
- ❌ Tokens de sessão em `localStorage`/`sessionStorage`.
- ❌ Uma variável de ambiente sem o prefixo do framework no código do cliente (apenas `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` quando uma consulta por papel/rótulo funciona; `fireEvent` quando `userEvent` funciona.
- ❌ Testes de snapshot como asserção principal.
- ❌ Um `<div onClick>` onde cabe um `<button>`.

## Antes de finalizar um componente

- [ ] Nenhum `useEffect` que não esteja sincronizando com um sistema externo
- [ ] Estado no nível mais baixo que funcione; nada de contexto/global prematuro
- [ ] `key`s estáveis, baseadas em identidade (nunca índice do array em listas dinâmicas)
- [ ] Nenhuma memoização sem um motivo medido
- [ ] Conteúdo do usuário sanitizado; URLs com allowlist de esquema; nenhum token no armazenamento web
- [ ] Elementos semânticos + rótulos; caminho de teclado e foco tratados
- [ ] Testes que assertam comportamento (consultas por papel, `userEvent`, MSW) — nada de snapshots
- [ ] Nenhuma abstração especulativa — um wrapper/prop/contexto sem necessidade no presente é apagado
