---
name: brunofaust-frontend-style
description: >-
  Use antes de edições ou revisões de frontend envolvendo componentes React, hooks, estado, testes, segurança do navegador, acessibilidade, desempenho ou animação.
disable-model-invocation: false
user-invocable: true
---

# Guia de estilo de frontend (resumido)

A contraparte de frontend de `brunofaust-python-style`: **um único ponto de entrada** para o trabalho em React e no navegador,
com cada dimensão em sua própria referência. Leia a referência correspondente ANTES do trabalho profundo nessa área.

**O minimalismo também se aplica aqui.** O padrão é o componente mais simples que satisfaça o requisito ATUAL
—sem abstração especulativa, sem cerimônia de perfuração de props, sem wrapper que apenas repassa.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(o princípio é independente de linguagem; as formas-alvo ali se traduzem diretamente em componentes).

**Ordem de solução (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de
editar, liste todos os lugares que a mudança alcança: chamadores, testes, fixtures, configuração, exports. Depois adote
a primeira opção que funcione por completo: pule o que não foi solicitado (nomeie-o em uma linha) → reutilize um componente da casa,
hook ou padrão já existente no repositório (um componente da casa vence um widget nativo) → a
plataforma/navegador ou o framework → uma dependência instalada → o mínimo de código novo. Nunca adicione um
pacote por algumas linhas. Correções de bug: busque (grep) todos os chamadores e corrija a causa raiz uma vez no componente
compartilhado ou hook. Exclusão vence adição; sem props ou variantes "para depois"; código movido mantém seus
estados de validação, erro e carregamento. Nunca corte validação em fronteiras de confiança, segurança ou
acessibilidade. Termine cada resposta com uma linha sobre o que foi pulado ou não verificado.

**As regras do projeto prevalecem sobre o minimalismo**: esquemas validados em tempo de execução em cada fronteira (o equivalente
de frontend do Pydantic, por exemplo zod — nunca confie em um payload bruto de API), sem fallbacks silenciosos ou
valores padrão hardcoded para dados obrigatórios, sem singletons em nível de módulo mantendo estado por usuário ou
por tenant (uma instância de servidor reutilizada pode vazar os dados de um tenant para outro), e cada gate de qualidade (tsc, eslint, testes, `prek.toml.example`) sempre se aplica.

## Princípios centrais

1. **`useEffect` é para sincronizar com um sistema EXTERNO** — não para estado derivado, não para
   reset na mudança de prop (use `key={id}`), não para "executar na montagem". A maioria dos efeitos que você busca é um bug.
2. **O estado vive no nível mais baixo que funciona** — local → elevar → URL → estado no servidor → contexto →
   global. Recorrer primeiro ao estado global é o erro arquitetural mais comum.
3. **Não memorize por padrão** (compilador do React 19). Recorra a `useMemo`/`useCallback`/`memo` quando um
   profiler mostrar um custo real, não preventivamente.
4. **Nunca renderize HTML não sanitizado**; aplique allowlist de esquema a cada URL; sessões em
   cookies `HttpOnly; Secure; SameSite`, nunca em `localStorage`.
5. **Teste comportamento, não implementação** — `getByRole` primeiro, `userEvent` em vez de `fireEvent`, mock na
   camada de rede (MSW), sem testes de snapshot.
6. **Acessibilidade não é uma etapa posterior** — elementos semânticos, rótulos reais, gerenciamento de foco e
   caminhos de teclado fazem parte de "pronto".

## Tabela de referências

| Se você está… | Leia |
| --- | --- |
| Escrevendo/revisando componentes e hooks — `useEffect`, localização do estado, estado derivado, closures obsoletas, keys, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escrevendo testes de frontend — prioridade de consultas do RTL, `userEvent`, MSW, asserções assíncronas, `renderHook`, axe, Playwright, cobertura por camada | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando conteúdo do usuário, lidando com tokens/sessões/variáveis de ambiente, configurando um CSP, incorporando scripts de terceiros | [`references/web-security.md`](references/web-security.md) |
| Auditando um arquivo alterado antes de entregar (a lista de verificação de julgamento que `/ship` + `/ship-pr` executam) | [`references/audit.md`](references/audit.md) |
| Configuração de hook de referência — um `prek.toml` completo e comentado ligando a higiene do repositório + os gates tsc/eslint/prettier/knip/audit que esta skill pressupõe em execução. Copie-o para a raiz do seu repositório **e renomeie-o para `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Desempenho** — memorização, tamanho do bundle, busca de dados, Server Components, streaming | a skill **`vercel-react-best-practices`** *(de origem vendored da Vercel — mantida no lugar para que as atualizações upstream continuem fluindo; 75 arquivos de regra em seu `rules/`)* |
| **Composição** — componentes compostos, render props, provedores de contexto, APIs flexíveis de componentes | a skill **`vercel-composition-patterns`** *(vendored)* |
| **Animação** — a View Transition API, `<ViewTransition>`, `addTransitionType`, integração com Next.js | a skill **`vercel-react-view-transitions`** *(vendored)* |
| **Revisão de acessibilidade / UX** — a lista de verificação Web Interface Guidelines | a skill **`web-design-guidelines`** *(vendored)* |

**Por que quatro são referenciadas, não incorporadas.** Essas skills são **vendored** — mantidas byte a byte idênticas ao
upstream para que `scripts/vendor_sync.py` possa receber melhorias (a Vercel atualiza ativamente
`vercel-react-best-practices` para novas versões do React). Copiar seus corpos para cá as bifurcaria permanentemente.
Elas permanecem instaladas ao lado desta skill (declaradas em `claude-all.json`, de modo que instalar esta
instala-as), e esta skill é o único ponto de entrada que roteia para elas.

## Regras rápidas — o que NÃO fazer

- ❌ `useEffect` para calcular estado derivado → calcule durante a renderização.
- ❌ `useEffect` para resetar o estado na mudança de prop → `key={id}`.
- ❌ `index` de array como `key` para uma lista reordenável/filtrável.
- ❌ Recorrer a contexto/estado global antes de tentar estado local + elevação.
- ❌ `useMemo`/`useCallback`/`memo` genéricos "para desempenho" sem medição.
- ❌ `dangerouslySetInnerHTML` em qualquer coisa não sanitizada pelo DOMPurify.
- ❌ Um `href`/`src` bruto proveniente de dados do usuário (aplique allowlist ao esquema — bloqueie `javascript:`/`data:`).
- ❌ Tokens de sessão em `localStorage`/`sessionStorage`.
- ❌ Uma variável de ambiente sem prefixo de framework no código do cliente (apenas `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` quando uma consulta por papel/rótulo funciona; `fireEvent` quando `userEvent` funciona.
- ❌ Testes de snapshot como asserção principal.
- ❌ Um `<div onClick>` onde cabe um `<button>`.

## Antes de finalizar um componente

- [ ] Nenhum `useEffect` que não esteja sincronizando com um sistema externo
- [ ] Estado no nível mais baixo que funciona; sem contexto/global prematuro
- [ ] `key`s estáveis e baseadas em identidade (nunca índice de array em listas dinâmicas)
- [ ] Sem memorização sem um motivo medido
- [ ] Conteúdo do usuário sanitizado; URLs com allowlist de esquema; nenhum token em armazenamento web
- [ ] Elementos semânticos + rótulos; caminho de teclado e foco tratados
- [ ] Testes que verificam comportamento (consultas por papel, `userEvent`, MSW) — não snapshots
- [ ] Sem abstração especulativa — um wrapper/prop/contexto que não serve a uma necessidade presente é excluído
