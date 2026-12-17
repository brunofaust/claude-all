---
name: brunofaust-frontend-style
description: >-
  Use antes de edições ou revisões de frontend envolvendo componentes React, hooks, estado, testes, segurança no navegador, acessibilidade, desempenho ou animação.
disable-model-invocation: false
user-invocable: true
---

# Guia de Estilo Frontend (resumido)

A contraparte frontend do `brunofaust-python-style`: **um único ponto de entrada** para trabalho com React e navegador,
com cada dimensão em sua própria referência. Leia a referência correspondente ANTES de trabalhar profundamente nessa área.

**O minimalismo se aplica aqui também.** O padrão é o componente mais simples que satisfaz o REQUISITO ATUAL
— nenhuma abstração especulativa, nenhuma cerimônia de prop-drilling, nenhum wrapper que apenas encaminha.
→ [`brunofaust-python-style`'s `yagni.md`](../../python/brunofaust-python-style/references/yagni.md)
(o princípio é independente de linguagem; as formas alvo lá se traduzem diretamente para componentes).

**Ordem da solução (de [ponytail](https://github.com/DietrichGebert/ponytail), MIT).** Antes
de editar, liste todos os lugares que a mudança alcança: chamadores, testes, fixtures, configuração, exportações. Então tome
a primeira opção que funcione completamente: pule o que não foi pedido (nomeie em uma linha) → reutilize um componente,
hook ou padrão da casa já no repositório (um componente da casa vence um widget nativo) → a
plataforma/navegador ou framework → uma dependência instalada → o mínimo de código novo. Nunca adicione um
pacote para algumas linhas. Correções de bugs: faça grep em todos os chamadores e corrija a causa-raiz uma vez no
componente ou hook compartilhado. Exclusão vence adição; nenhum prop ou versão "para depois"; código movido mantém seus
estados de validação, erro e carregamento. Nunca corte validação em limites de confiança, segurança ou
acessibilidade. Termine toda resposta com uma linha sobre o que foi pulado ou deixado sem checagem.

**Regras do projeto sobrepõem o minimalismo**: esquemas validados em tempo de execução em todo limite (o equivalente
frontend do Pydantic, por exemplo zod — nunca confie em um payload bruto de API), nenhum fallback silencioso ou
valores padrão codificados para dados obrigatórios, nenhum singleton em nível de módulo mantendo estado por usuário ou
por inquilino (uma instância de servidor reutilizada pode vazar dados de um inquilino para outro), e todo gate de qualidade (tsc, eslint, testes, `prek.toml.example`) sempre se aplica.

## Princípios essenciais

1. **`useEffect` é para sincronizar com um sistema EXTERNO** — não estado derivado, não
   redefinição em mudança de prop (use `key={id}`), não "executar ao montar". A maioria dos efeitos que você recorre é um bug.
2. **O estado vive no nível mais baixo que funciona** — local → elevar → URL → estado do servidor → contexto →
   global. Recorrer ao estado global primeiro é o erro arquitetônico mais comum.
3. **Não memoize por padrão** (compilador do React 19). Recorra a `useMemo`/`useCallback`/`memo` quando um
   analisador de desempenho mostrar um custo real, não antecipadamente.
4. **Nunca renderize HTML não sanitizado**; permite-lista de esquema em toda URL; sessões em cookies `HttpOnly; Secure;
   SameSite`, nunca `localStorage`.
5. **Teste comportamento, não implementação** — `getByRole` primeiro, `userEvent` em vez de `fireEvent`, simule na
   camada de rede (MSW), sem testes de snapshot.
6. **Acessibilidade não é uma passagem posterior** — elementos semânticos, rótulos reais, gerenciamento de foco e
   caminhos de teclado fazem parte de "feito".

## Tabela de referências

| Se você está… | Leia |
| --- | --- |
| Escrevendo/revisando componentes & hooks — `useEffect`, localização de estado, estado derivado, fechamentos obsoletos, chaves, React 19 (`use`, `useOptimistic`, `useActionState`, ref-as-prop) | [`references/react-correctness.md`](references/react-correctness.md) |
| Escrevendo testes de frontend — prioridade de consulta RTL, `userEvent`, MSW, asserções assíncronas, `renderHook`, axe, Playwright, cobertura por camada | [`references/react-testing.md`](references/react-testing.md) |
| Renderizando conteúdo do usuário, lidando com tokens/sessões/variáveis de ambiente, definindo um CSP, incorporando scripts de terceiros | [`references/web-security.md`](references/web-security.md) |
| Auditando um arquivo alterado antes de enviar (a lista de verificação de julgamento `/ship` + `/ship-pr` executado) | [`references/audit.md`](references/audit.md) |
| Configuração de hook de referência — um `prek.toml` completo e comentado com higiene de repositório + os gates tsc/eslint/prettier/knip/audit que esta habilidade assume estarem em execução. Coloque-o para a raiz do seu repositório **e renomeie-o para `prek.toml`** | [`prek.toml.example`](prek.toml.example) |
| **Desempenho** — memoização, tamanho do pacote, busca de dados, Componentes de Servidor, streaming | a habilidade **`vercel-react-best-practices`** *(vendida do Vercel — mantida no lugar para que atualizações upstream continuem fluindo; 75 arquivos de regras sob seu `rules/`)* |
| **Composição** — componentes compostos, props de renderização, provedores de contexto, APIs de componente flexíveis | a habilidade **`vercel-composition-patterns`** *(vendida)* |
| **Animação** — a View Transition API, `<ViewTransition>`, `addTransitionType`, integração Next.js | a habilidade **`vercel-react-view-transitions`** *(vendida)* |
| **Revisão de Acessibilidade / UX** — a lista de verificação de Diretrizes de Interface da Web | a habilidade **`web-design-guidelines`** *(vendida)* |

**Por que quatro são referenciadas, não incorporadas.** Essas habilidades são **vendidas** — mantidas byte-iguais ao
upstream para que o `scripts/vendor_sync.py` possa buscar melhorias (o Vercel atualiza ativamente
`vercel-react-best-practices` para novas versões do React). Copiar seus corpos aqui as bifurcaria permanentemente.
Elas permanecem instaladas ao lado desta habilidade (declaradas em `claude-all.json`, então instalar esta uma
instala elas), e esta habilidade é o único ponto de entrada que as roteia.

## Regras rápidas — o que NÃO fazer

- ❌ `useEffect` para calcular estado derivado → calcule durante a renderização.
- ❌ `useEffect` para redefinir estado em mudança de prop → `key={id}`.
- ❌ Índice de array como `key` para uma lista reordenável/filtrável.
- ❌ Recorrer a estado global/contexto antes de tentar local + elevar.
- ❌ `useMemo`/`useCallback`/`memo` genérico "para desempenho" sem medição.
- ❌ `dangerouslySetInnerHTML` em algo não sanitizado pelo DOMPurify.
- ❌ Um `href`/`src` bruto de dados do usuário (permite-lista do esquema — bloqueie `javascript:`/`data:`).
- ❌ Tokens de sessão em `localStorage`/`sessionStorage`.
- ❌ Uma variável de ambiente sem prefixo de framework no código do navegador (apenas `NEXT_PUBLIC_*` / `VITE_*`).
- ❌ `getByTestId` quando uma consulta de papel/rótulo funciona; `fireEvent` quando `userEvent` funciona.
- ❌ Testes de snapshot como afirmação primária.
- ❌ Um `<div onClick>` onde um `<button>` pertence.

## Antes de finalizar um componente

- [ ] Nenhum `useEffect` que não esteja sincronizando com um sistema externo
- [ ] Estado no nível mais baixo que funciona; nenhum contexto/global prematuro
- [ ] `key`s estáveis e baseados em identidade (nunca índice de array em listas dinâmicas)
- [ ] Nenhuma memoização sem uma razão medida
- [ ] Conteúdo do usuário sanitizado; URLs permite-listadas; nenhum token em armazenamento da web
- [ ] Elementos semânticos + rótulos; caminho de teclado e foco tratados
- [ ] Testes que afirmam comportamento (consultas de papel, `userEvent`, MSW) — não snapshots
- [ ] Nenhuma abstração especulativa — um wrapper/prop/contexto que não serve a nenhuma necessidade presente é excluído
