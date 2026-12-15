---
name: brunofaust-frontend-style
description: >-
  Use antes de editar ou revisar código frontend envolvendo componentes React, hooks, estado, testes, segurança no navegador, acessibilidade, desempenho ou animação.
disable-model-invocation: false
user-invocable: true
---

# Guia de estilo frontend (resumido)

O equivalente frontend de `brunofaust-python-style`: **um único ponto de entrada** para trabalho com React e navegador,
com cada dimensão em sua referência própria. Leia a referência correspondente antes de um trabalho profundo nessa área.

**O minimalismo também vale aqui.** O padrão é o componente mais simples que atende ao requisito atual
— sem abstração especulativa, sem cerimônia de prop-drilling, sem wrapper que só repassa valores.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(o princípio não depende da linguagem; as formas-alvo ali se traduzem diretamente para componentes).

**Ordem de solução (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de
editar, liste todos os lugares que a mudança alcança: chamadores, testes, fixtures, configuração, exports. Depois adote
a primeira opção que funcione por completo: pule o que não foi pedido (registre em uma linha) → reutilize um componente da casa,
hook ou padrão já existente no repositório (um componente da casa vale mais que um widget nativo) → a
plataforma/navegador ou o framework → uma dependência instalada → o mínimo de código novo. Não adicione um
pacote por algumas linhas. Em correções de bug: busque todos os chamadores e corrija a causa raiz uma vez no componente
compartilhado ou hook. Remover vale mais que adicionar; sem props ou variantes "para depois"; código movido mantém seus
estados de validação, erro e carregamento. Não corte validação em fronteiras de confiança, segurança ou
acessibilidade. Termine cada resposta com uma linha sobre o que foi pulado ou não verificado.

**Regras do projeto prevalecem sobre o minimalismo**: schemas validados em tempo de execução em cada fronteira (o equivalente frontend
do Pydantic, por exemplo zod — nunca confie em um payload bruto da API), sem fallbacks silenciosos ou
valores padrão hardcoded para dados obrigatórios, sem singletons em nível de módulo segurando estado por usuário ou
por tenant (uma instância reutilizada de servidor pode vazar dados de um tenant para outro), e todo gate de qualidade (tsc, eslint, testes, `prek.toml.example`) sempre se aplica.

## Princípios centrais

1. **`useEffect` serve para sincronizar com um sistema externo** — não para estado derivado, não para
   resetar ao mudar uma prop (use `key={id}`), não para "rodar ao montar". A maioria dos effects que você busca é um bug.
2. **O estado vive no nível mais baixo que funciona** — local → subir → URL → estado do servidor → contexto →
   global. Recorrer primeiro ao estado global é o erro arquitetural mais comum.
3. **Não memorize por padrão** (compilador do React 19). Recorra a `useMemo`/`useCallback`/`memo` quando um
   profiler mostrar um custo real, não preventivamente.
4. **Nunca renderize HTML sem sanitização**; aplique allowlist de esquema em cada URL; sessões em cookies `HttpOnly; Secure;
   SameSite`, nunca em `localStorage`.
5. **Teste comportamento, não implementação** — `getByRole` primeiro, `userEvent` em vez de `fireEvent`, mock na
   camada de rede (MSW), sem testes de snapshot.
6. **Acessibilidade não é uma etapa posterior** — elementos semânticos, rótulos reais, gestão de foco e
   caminhos de teclado fazem parte do "pronto".

## Tabela de referências

| Se você está… | Leia |
| --- | --- |
| Escrevendo/revisando componentes e hooks — `useEffect`, localização do estado, estado derivado, stale closures, keys, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escrevendo testes frontend — prioridade de queries do RTL, `userEvent`, MSW, asserções assíncronas, `renderHook`, axe, Playwright, cobertura por camada | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando conteúdo do usuário, tratando tokens/sessões/variáveis de ambiente, definindo um CSP, incorporando scripts de terceiros | [`references/web-security.md`](references/web-security.md) |
| Auditando um arquivo alterado antes de entregar (a checklist de julgamento que `/ship` + `/ship-pr` executam) | [`references/audit.md`](references/audit.md) |
| Configuração de hook de referência — um `prek.toml` completo e comentado ligando higiene do repositório + os gates tsc/eslint/prettier/knip/audit que esta skill pressupõe em execução. Copie para a raiz do seu repositório **e renomeie para `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Desempenho** — memoização, tamanho do bundle, busca de dados, Server Components, streaming | a skill **`vercel-react-best-practices`** *(vendored da Vercel — mantida no lugar para que atualizações upstream continuem fluindo; 75 arquivos de regra em seu `rules/`)* |
| **Composição** — componentes compostos, render props, provedores de contexto, APIs flexíveis de componentes | a skill **`vercel-composition-patterns`** *(vendored)* |
| **Animação** — a View Transition API, `<ViewTransition>`, `addTransitionType`, integração com Next.js | a skill **`vercel-react-view-transitions`** *(vendored)* |
| **Revisão de acessibilidade / UX** — a checklist das Web Interface Guidelines | a skill **`web-design-guidelines`** *(vendored)* |

**Por que quatro são referenciadas, não incorporadas.** Essas skills são **vendored** — mantidas byte a byte idênticas
ao upstream para que `scripts/vendor_sync.py` possa trazer melhorias (a Vercel atualiza ativamente
`vercel-react-best-practices` para novas versões do React). Copiar seus corpos para cá as bifurcaria permanentemente.
Elas permanecem instaladas ao lado desta skill (declaradas em `claude-all.json`, de modo que instalar esta instala
aquelas), e esta skill é o ponto de entrada único que roteia para elas.

## Regras rápidas — o que não fazer

- ❌ `useEffect` para calcular estado derivado → calcule durante a renderização.
- ❌ `useEffect` para resetar estado ao mudar uma prop → `key={id}`.
- ❌ `index` de array como `key` em uma lista reordenável/filtrável.
- ❌ Recorrer a contexto/estado global antes de tentar estado local + subir estado.
- ❌ `useMemo`/`useCallback`/`memo` genéricos "por desempenho" sem medição.
- ❌ `dangerouslySetInnerHTML` em qualquer coisa não sanitizada com DOMPurify.
- ❌ Um `href`/`src` bruto vindo de dados do usuário (aplique allowlist ao esquema — bloqueie `javascript:`/`data:`).
- ❌ Tokens de sessão em `localStorage`/`sessionStorage`.
- ❌ Uma variável de ambiente sem prefixo de framework no código do cliente (somente `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` quando uma query por papel/rótulo funciona; `fireEvent` quando `userEvent` funciona.
- ❌ Testes de snapshot como asserção principal.
- ❌ Um `<div onClick>` onde cabe um `<button>`.

## Antes de finalizar um componente

- [ ] Nenhum `useEffect` que não esteja sincronizando com um sistema externo
- [ ] Estado no nível mais baixo que funciona; sem contexto/global prematuro
- [ ] `key`s estáveis e baseadas em identidade (nunca índice de array em listas dinâmicas)
- [ ] Sem memoização sem uma razão medida
- [ ] Conteúdo do usuário sanitizado; URLs com allowlist de esquema; nenhum token em armazenamento web
- [ ] Elementos semânticos + rótulos; caminho de teclado e foco tratados
- [ ] Testes que validam comportamento (queries por papel, `userEvent`, MSW) — não snapshots
- [ ] Sem abstração especulativa — um wrapper/prop/contexto que não serve a uma necessidade presente é removido
