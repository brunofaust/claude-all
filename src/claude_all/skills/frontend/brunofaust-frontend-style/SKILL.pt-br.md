---
name: brunofaust-frontend-style
description: >-
  Use antes de edições ou revisões de frontend envolvendo componentes React, hooks, estado, testes, segurança do navegador, acessibilidade, desempenho ou animação.
disable-model-invocation: false
user-invocable: true
---

# Guia de Estilo de Frontend (resumido)

O contraparte de frontend do `brunofaust-python-style`: **um ponto de entrada** para trabalho com React e navegador, com cada dimensão em sua própria referência. Leia a referência correspondente ANTES do trabalho profundo naquela área.

**O minimalismo se aplica aqui também.** O padrão é o componente mais simples que satisfaz o REQUISITO ATUAL — nenhuma abstração especulativa, nenhuma cerimônia de prop-drilling, nenhum wrapper que apenas encaminha.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(o princípio é independente de linguagem; as formas alvo lá se traduzem diretamente para componentes).

**Ordem da solução (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes de editar, liste todos os lugares que a mudança alcança: chamadores, testes, fixtures, configurações, exportações. Então tome a primeira opção que funciona totalmente: pule o que não foi perguntado (nomeie em uma linha) → reutilize um componente, hook ou padrão da casa já no repo (um componente da casa vence um widget nativo) → a plataforma/navegador ou framework → uma dependência instalada → o mínimo de novo código. Nunca adicione um pacote para algumas linhas. Correções de bugs: faça grep em todos os chamadores e corrija a causa raiz uma vez no componente ou hook compartilhado. Exclusão vence adição; nenhum "para depois" props ou variantes; código movido mantém seus estados de validação, erro e carregamento. Nunca corte validação em limites de confiança, segurança ou acessibilidade. Termine cada resposta com uma linha sobre o que foi pulado ou deixado sem checar.

**As regras do projeto sobrepõem o minimalismo**: schemas validados em tempo de execução em todo limite (o equivalente de frontend do Pydantic, por exemplo zod — nunca confie em um payload de API bruto), nenhum fallback silencioso ou valores default hardcoded para dados obrigatórios, nenhum singleton de nível de módulo mantendo estado por usuário ou por tenant (uma instância de servidor reutilizada pode vazar os dados de um tenant para outro), e todo gate de qualidade (tsc, eslint, testes, `prek.toml.example`) sempre se aplica.

## Princípios fundamentais

1. **`useEffect` é para sincronizar com um sistema EXTERNO** — não estado derivado, não
   reset-on-prop-change (use `key={id}`), não "executar ao montar". A maioria dos efeitos que você recorre é um bug.
2. **O estado vive no nível mais baixo que funciona** — local → levantar → URL → estado de servidor → contexto →
   global. Alcançar estado global primeiro é o erro arquitetônico mais comum.
3. **Não memoize por padrão** (compiler React 19). Alcance `useMemo`/`useCallback`/`memo` quando um
   profiler mostrar um custo real, não preventivamente.
4. **Nunca renderize HTML não sanitizado**; permita em lista de esquema toda URL; sessões em cookies `HttpOnly; Secure;
   SameSite`, nunca `localStorage`.
5. **Teste comportamento, não implementação** — `getByRole` primeiro, `userEvent` sobre `fireEvent`, simule na
   camada de rede (MSW), nenhum teste de snapshot.
6. **Acessibilidade não é uma passagem posterior** — elementos semânticos, rótulos reais, gerenciamento de foco e
   caminhos de teclado fazem parte de "feito".

## Tabela de referências

| Se você está… | Leia |
| --- | --- |
| Escrevendo/revisando componentes & hooks — `useEffect`, localização do estado, estado derivado, fechamentos obsoletos, chaves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escrevendo testes de frontend — prioridade de consulta RTL, `userEvent`, MSW, asserções assíncronas, `renderHook`, axe, Playwright, cobertura por camada | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando conteúdo do usuário, lidando com tokens/sessões/variáveis de ambiente, definindo um CSP, incorporando scripts de terceiros | [`references/web-security.md`](references/web-security.md) |
| Auditoria de um arquivo alterado antes de enviar (a lista de verificação de julgamento `/ship` + `/ship-pr` run) | [`references/audit.md`](references/audit.md) |
| Configuração de hook de referência — um `prek.toml` completo e comentado com higiene de repo + gates tsc/eslint/prettier/knip/audit que esta skill pressupõe que estejam rodando. Copie para a raiz do seu repo **e renomeie para `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Desempenho** — memoização, tamanho do bundle, busca de dados, Server Components, streaming | a skill **`vercel-react-best-practices`** *(vendida do Vercel — mantida no lugar para que atualizações upstream continuem fluindo; 75 arquivos de regras sob seu `rules/`)* |
| **Composição** — componentes compostos, render props, provedores de contexto, APIs de componentes flexíveis | a skill **`vercel-composition-patterns`** *(vendida)* |
| **Animação** — a View Transition API, `<ViewTransition>`, `addTransitionType`, integração Next.js | a skill **`vercel-react-view-transitions`** *(vendida)* |
| **Acessibilidade / revisão UX** — a lista de verificação Web Interface Guidelines | a skill **`web-design-guidelines`** *(vendida)* |

**Por que quatro são referenciadas, não dobradas.** Essas skills são **vendidas** — mantidas byte-identicas ao
upstream para que `scripts/vendor_sync.py` possa trazer melhorias (Vercel atualiza ativamente
`vercel-react-best-practices` para novas versões do React). Copiar seus corpos aqui as bifurcaria permanentemente.
Elas permanecem instaladas ao lado desta skill (declaradas em `claude-all.json`, então instalar esta uma
instala elas), e esta skill é o único ponto de entrada que roteia para elas.

## Regras rápidas — o que NÃO fazer

- ❌ `useEffect` para calcular estado derivado → calcule durante a renderização.
- ❌ `useEffect` para resetar estado na mudança de prop → `key={id}`.
- ❌ Índice de array `index` como `key` para uma lista reordenável/filtrable.
- ❌ Alcançar estado global/contexto antes de tentar local + levantar.
- ❌ `useMemo`/`useCallback`/`memo` "para desempenho" sem medição.
- ❌ `dangerouslySetInnerHTML` em algo não sanitizado pelo DOMPurify.
- ❌ Um `href`/`src` bruto de dados do usuário (permita o esquema — bloqueie `javascript:`/`data:`).
- ❌ Tokens de sessão em `localStorage`/`sessionStorage`.
- ❌ Uma variável de ambiente não prefixada por framework no código client (apenas `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` quando uma consulta por papel/rótulo funciona; `fireEvent` quando `userEvent` funciona.
- ❌ Testes de snapshot como asserção primária.
- ❌ Um `<div onClick>` onde um `<button>` pertence.

## Antes de finalizar um componente

- [ ] Nenhum `useEffect` que não sincronize com um sistema externo
- [ ] Estado no nível mais baixo que funciona; nenhum contexto/global prematuro
- [ ] Chaves baseadas em identidade estáveis (nunca índice de array em listas dinâmicas)
- [ ] Nenhuma memoização sem uma razão medida
- [ ] Conteúdo do usuário sanitizado; URLs permitidas em esquema; nenhum token em armazenamento web
- [ ] Elementos semânticos + rótulos; caminho de teclado e foco tratados
- [ ] Testes que afirmam comportamento (consultas por papel, `userEvent`, MSW) — não snapshots
- [ ] Nenhuma abstração especulativa — um wrapper/prop/contexto que serve a nenhuma necessidade presente é deletado
