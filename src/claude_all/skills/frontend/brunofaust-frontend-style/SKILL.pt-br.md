---
name: brunofaust-frontend-style
description: >-
  Use antes de edições ou revisões de frontend envolvendo componentes React, hooks, estado, testes, segurança do navegador, acessibilidade, desempenho ou animação.
disable-model-invocation: false
user-invocable: true
---

# Guia de Estilo Frontend (condensado)

A contraparte frontend do `brunofaust-python-style`: **um único ponto de entrada** para trabalho com React e navegador, com cada dimensão em sua própria referência. Leia a referência correspondente ANTES do trabalho profundo naquela área.

**Minimalismo se aplica aqui também.** O padrão é o componente mais simples que satisfaça o REQUISITO ATUAL — nenhuma abstração especulativa, nenhuma cerimônia de prop-drilling, nenhum wrapper que apenas encaminha.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(o princípio é independente de linguagem; os alvos ali se traduzem diretamente para componentes).

**Ordem da solução (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de editar, liste todos os lugares que a mudança alcança: chamadores, testes, fixtures, configurações, exportações. Então tome a primeira opção que funcione completamente: pule o que não foi perguntado (nomeie em uma linha) → reutilize um componente, hook ou padrão da casa já no repo (um componente da casa vence um widget nativo) → a plataforma/navegador ou framework → uma dependência instalada → o mínimo de código novo. Nunca adicione um pacote para algumas linhas. Correções de bugs: grep em todos os chamadores e corrija a causa raiz uma vez no componente ou hook compartilhado. Exclusão supera adição; nenhum "para depois" props ou variantes; código movido mantém seus estados de validação, erro e carregamento. Nunca corte validação em limites de confiança, segurança ou acessibilidade. Termine cada resposta com uma linha sobre o que foi pulado ou deixado sem checar.

**Regras do projeto sobrescrevem minimalismo**: esquemas validados em tempo de execução em todos os limites (o equivalente frontend do Pydantic, e.g. zod — nunca confie em um payload de API bruto), nenhum fallback silencioso ou valores default hardcoded para dados obrigatórios, nenhum singleton em nível de módulo segurando estado por usuário ou por tenant (uma instância de servidor reutilizada pode vazar os dados de um tenant para outro), e todo gate de qualidade (tsc, eslint, testes, `prek.toml.example`) sempre se aplica.

## Princípios Fundamentais

1. **`useEffect` é para sincronizar com um sistema EXTERNO** — não estado derivado, não reset-on-prop-change (use `key={id}`), não "executar no mount". A maioria dos efeitos que você alcança é um bug.
2. **O estado vive no nível mais baixo que funciona** — local → levantar → URL → estado de servidor → contexto → global. Alcançar estado global primeiro é o erro arquitetônico mais comum.
3. **Não memoize por padrão** (compilador React 19). Alcance `useMemo`/`useCallback`/`memo` quando um profiler mostrar um custo real, não preventivamente.
4. **Nunca renderize HTML não sanitizado**; permita somente esquemas de URL; sessões em cookies `HttpOnly; Secure; SameSite`, nunca `localStorage`.
5. **Teste comportamento, não implementação** — `getByRole` primeiro, `userEvent` sobre `fireEvent`, simule na camada de rede (MSW), nenhum teste de snapshot.
6. **Acessibilidade não é uma passagem posterior** — elementos semânticos, rótulos reais, gerenciamento de foco e caminhos de teclado fazem parte de "feito".

## Tabela de Referências

| Se você está… | Leia |
| --- | --- |
| Escrevendo/revisando componentes e hooks — `useEffect`, localização de estado, estado derivado, fechamentos estáticos, chaves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escrevendo testes de frontend — prioridade de consulta RTL, `userEvent`, MSW, asserções assíncronas, `renderHook`, axe, Playwright, cobertura por camada | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando conteúdo do usuário, manipulando tokens/sessões/variáveis de ambiente, definindo um CSP, incorporando scripts de terceiros | [`references/web-security.md`](references/web-security.md) |
| Auditoria de um arquivo alterado antes de enviar (o checklist de julgamento `/ship` + execução `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuração de hook de referência — um `prek.toml` completo e comentado wireando higiene de repo + os gates tsc/eslint/prettier/knip/audit que esta skill assume estarem em execução. Copie para a raiz do seu repo **e renomeie para `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Performance** — memoização, tamanho do bundle, busca de dados, Server Components, streaming | a **habilidade `vercel-react-best-practices`** *(vendida do Vercel — mantida no lugar para que atualizações upstream continuem fluindo; 75 arquivos de regras sob seu `rules/`)* |
| **Composição** — componentes compostos, props de renderização, provedores de contexto, APIs de componentes flexíveis | a **habilidade `vercel-composition-patterns`** *(vendida)* |
| **Animação** — API de Transição de Visualização, `<ViewTransition>`, `addTransitionType`, integração Next.js | a **habilidade `vercel-react-view-transitions`** *(vendida)* |
| **Revisão de Acessibilidade / UX** — checklist de Diretrizes de Interface Web | a **habilidade `web-design-guidelines`** *(vendida)* |

**Por que quatro são referenciadas, não dobradas.** Essas habilidades são **vendidas** — mantidas byte-identicas ao upstream para que `scripts/vendor_sync.py` possa buscar melhorias (Vercel atualiza ativamente `vercel-react-best-practices` para novas versões do React). Copiar seus corpos aqui as bifurcaria permanentemente. Elas permanecem instaladas ao lado desta skill (declaradas em `claude-all.json`, então instalar esta uma as instala), e esta skill é o único ponto de entrada que as roteia.

## Regras Rápidas — o que NÃO Fazer

- ❌ `useEffect` para computar estado derivado → computar durante renderização.
- ❌ `useEffect` para resetar estado em mudança de prop → `key={id}`.
- ❌ Índice de array como `key` para uma lista reordenável/filtrável.
- ❌ Alcançando contexto/estado global antes de tentar local + levantar.
- ❌ `useMemo`/`useCallback`/`memo` genérico "para desempenho" sem medição.
- ❌ `dangerouslySetInnerHTML` em qualquer coisa não sanitizada pelo DOMPurify.
- ❌ Um `href`/`src` bruto de dados do usuário (permitir somente o esquema — bloquear `javascript:`/`data:`).
- ❌ Tokens de sessão em `localStorage`/`sessionStorage`.
- ❌ Uma variável de ambiente não prefixada pelo framework em código cliente (apenas `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` quando uma consulta de papel/rótulo funciona; `fireEvent` quando `userEvent` funciona.
- ❌ Testes de snapshot como a asserção primária.
- ❌ Um `<div onClick>` onde um `<button>` pertence.

## Antes de Finalizar um Componente

- [ ] Nenhum `useEffect` que não está sincronizando com um sistema externo
- [ ] Estado no nível mais baixo que funciona; nenhum contexto/global prematuro
- [ ] Chaves estáveis e baseadas em identidade (nunca índice de array em listas dinâmicas)
- [ ] Nenhuma memoização sem uma razão medida
- [ ] Conteúdo do usuário sanitizado; URLs permitidos por esquema; nenhum token em armazenamento da web
- [ ] Elementos semânticos + rótulos; caminho de teclado e foco tratados
- [ ] Testes que afirmam comportamento (consultas de papel, `userEvent`, MSW) — não snapshots
- [ ] Nenhuma abstração especulativa — um wrapper/prop/contexto que serve a nenhuma necessidade presente é deletado
