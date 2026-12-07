---
name: brunofaust-frontend-style
description: >-
  Use antes de edições ou revisões de frontend envolvendo componentes React, hooks, estado, testes, segurança do navegador, acessibilidade, desempenho ou animação.
disable-model-invocation: false
user-invocable: true
---

# Guia de Estilo Frontend (condensado)

A contraparte frontend do `brunofaust-python-style`: **um ponto de entrada** para trabalho com React e navegador,
com cada dimensão em sua própria referência. Leia a referência correspondente ANTES do trabalho profundo naquela área.

**O minimalismo se aplica aqui também.** O padrão é o componente mais simples que satisfaz o REQUISITO ATUAL
— nenhuma abstração especulativa, nenhuma cerimônia de prop-drilling, nenhum wrapper que apenas encaminha.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(o princípio é independente de linguagem; as formas alvo ali se traduzem diretamente para componentes).

**Ordem da solução (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes
de editar, liste todos os lugares que a mudança atinge: chamadores, testes, fixtures, configurações, exportações. Então tome
a primeira opção que funcione completamente: pule o que não foi perguntado (nomeie em uma linha) → reutilize um componente,
hook ou padrão da casa já presente no repositório (um componente da casa vence um widget nativo) → a
plataforma/navegador ou framework → uma dependência instalada → o mínimo de novo código. Nunca adicione um
pacote para algumas linhas. Correções de bugs: faça grep em todos os chamadores e corrija a causa raiz uma vez no
componente ou hook compartilhado. Deletar vence adicionar; nenhum prop ou variante "para depois"; código movido mantém
seus estados de validação, erro e carregamento. Nunca corte validação em fronteiras de confiança, segurança ou
acessibilidade. Termine cada resposta com uma linha sobre o que foi pulado ou deixado sem verificação.

**As regras do projeto sobrepõem o minimalismo**: esquemas validados em tempo de execução em toda fronteira (o equivalente
frontend do Pydantic, por exemplo zod — nunca confie em um payload de API bruto), nenhum fallback silencioso ou
valor padrão fixado para dados obrigatórios, nenhum singleton de nível de módulo mantendo estado por usuário ou
por tenant (uma instância de servidor reutilizada pode vazar dados de um tenant para outro), e todo portão de qualidade (tsc, eslint, testes, `prek.toml.example`) sempre se aplica.

## Princípios Core

1. **`useEffect` é para sincronizar com um sistema EXTERNO** — não estado derivado, não
   reset-on-prop-change (use `key={id}`), não "executar ao montar". A maioria dos efeitos que se recorre é um bug.
2. **O estado vive no nível mais baixo que funciona** — local → elevar → URL → estado de servidor → contexto →
   global. Recorrer ao estado global primeiro é o erro arquitetônico mais comum.
3. **Não memoize por padrão** (compilador React 19). Recorra a `useMemo`/`useCallback`/`memo` quando um
   profiler mostrar um custo real, não preventivamente.
4. **Nunca renderize HTML não sanitizado**; use allowlist de esquema em cada URL; sessões em cookies `HttpOnly; Secure;
   SameSite`, nunca `localStorage`.
5. **Teste comportamento, não implementação** — `getByRole` primeiro, `userEvent` sobre `fireEvent`, simule na
   camada de rede (MSW), sem testes de snapshot.
6. **Acessibilidade não é uma passagem posterior** — elementos semânticos, rótulos reais, gerenciamento de foco e
   caminhos de teclado fazem parte de "pronto".

## Tabela de Referências

| Se você está… | Leia |
| --- | --- |
| Escrevendo/revisando componentes e hooks — `useEffect`, localização de estado, estado derivado, fechamentos obsoletos, chaves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escrevendo testes de frontend — prioridade de consulta RTL, `userEvent`, MSW, asserções assíncronas, `renderHook`, axe, Playwright, cobertura por camada | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando conteúdo do usuário, lidando com tokens/sessões/variáveis de ambiente, definindo CSP, incorporando scripts de terceiros | [`references/web-security.md`](references/web-security.md) |
| Auditoria de um arquivo alterado antes de enviar (o checklist de julgamento `/ship` + execução `/ship-pr`) | [`references/audit.md`](references/audit.md) |
| Configuração de referência de hook — um `prek.toml` completo e comentado com higiene de repositório + os portões tsc/eslint/prettier/knip/audit que esta skill pressupõe estarem em execução. Copie-o para a raiz do seu repositório **e renomeie-o para `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Desempenho** — memoização, tamanho do pacote, busca de dados, Componentes de Servidor, streaming | a skill **`vercel-react-best-practices`** *(vendida do Vercel — mantida no lugar para que atualizações upstream continuem fluindo; 75 arquivos de regra sob seu `rules/`)* |
| **Composição** — componentes compostos, props de renderização, provedores de contexto, APIs flexíveis de componente | a skill **`vercel-composition-patterns`** *(vendida)* |
| **Animação** — View Transition API, `<ViewTransition>`, `addTransitionType`, integração Next.js | a skill **`vercel-react-view-transitions`** *(vendida)* |
| **Revisão de Acessibilidade / UX** — o checklist Web Interface Guidelines | a skill **`web-design-guidelines`** *(vendida)* |

**Por que quatro são referenciadas, não dobradas.** Essas skills são **vendidas** — mantidas byte-iguais ao
upstream para que `scripts/vendor_sync.py` possa trazer melhorias (o Vercel atualiza ativamente
`vercel-react-best-practices` para novas versões do React). Copiar seus corpos aqui as bifurcaria permanentemente.
Elas permanecem instaladas ao lado desta skill (declaradas em `claude-all.json`, então instalar esta uma
instala elas), e esta skill é o único ponto de entrada que as roteia.

## Regras Rápidas — o que NÃO fazer

- ❌ `useEffect` para calcular estado derivado → calcule durante a renderização.
- ❌ `useEffect` para resetar estado na mudança de prop → `key={id}`.
- ❌ Índice de `Array` como `key` para uma lista reordenável/filtrável.
- ❌ Alcançar contexto/estado global antes de tentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` generalizados "para desempenho" sem medição.
- ❌ `dangerouslySetInnerHTML` em algo não sanitizado pelo DOMPurify.
- ❌ Um `href`/`src` bruto de dados do usuário (allowlist o esquema — bloqueie `javascript:`/`data:`).
- ❌ Tokens de sessão em `localStorage`/`sessionStorage`.
- ❌ Uma variável de ambiente não prefixada pelo framework no código do cliente (apenas `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` quando uma consulta de papel/rótulo funciona; `fireEvent` quando `userEvent` funciona.
- ❌ Testes de snapshot como a afirmação primária.
- ❌ Um `<div onClick>` onde um `<button>` pertence.

## Antes de Finalizar um Componente

- [ ] Nenhum `useEffect` que não esteja sincronizando com um sistema externo
- [ ] Estado no nível mais baixo que funciona; nenhum contexto/global prematuro
- [ ] `key`s estáveis e baseados em identidade (nunca índice de array em listas dinâmicas)
- [ ] Nenhuma memoização sem uma razão medida
- [ ] Conteúdo do usuário sanitizado; URLs com allowlist de esquema; nenhum token em armazenamento web
- [ ] Elementos semânticos + rótulos; caminho de teclado e foco tratados
- [ ] Testes que afirmam comportamento (consultas de papel, `userEvent`, MSW) — não snapshots
- [ ] Nenhuma abstração especulativa — um wrapper/prop/contexto que não serve a nenhuma necessidade presente é deletado
