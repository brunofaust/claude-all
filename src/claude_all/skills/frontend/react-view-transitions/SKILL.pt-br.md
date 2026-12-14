---
name: vercel-react-view-transitions
description: "Use ao adicionar transições de página, animações de mudança de rota ou de elemento compartilhado em React/Next.js com a View Transition API (o componente ViewTransition)."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Transições de View do React

Anime entre estados de UI usando a API nativa do navegador `document.startViewTransition`. Declare *o que* com `<ViewTransition>`, dispare *quando* com `startTransition` / `useDeferredValue` / `Suspense`, controle *como* com classes CSS. Navegadores não suportados pulam animações graciosamente.

## Quando Animar

Todo `<ViewTransition>` deve comunicar um relacionamento espacial ou continuidade. Se você não puder articular o que comunica, não adicione.

Implemente **todos** os padrões aplicáveis desta lista, nesta ordem:

| Prioridade | Padrão | O que comunica |
|----------|---------|---------------------|
| 1 | **Elemento compartilhado** (`name`) | "Mesma coisa — indo mais fundo" |
| 2 | **Revelação Suspense** | "Dados carregados" |
| 3 | **Identidade de lista** (per-item `key`) | "Mesmos itens, novo arranjo" |
| 4 | **Mudança de estado** (`enter`/`exit`) | "Algo apareceu/sumiu" |
| 5 | **Mudança de rota** (nível de layout) | "Indo para um lugar novo" |

Esta é uma ordem de implementação, não uma lista de "escolha um". Implemente todo padrão que caiba no app. Pule apenas um padrão se o app não tiver caso de uso para ele.

### Escolhendo Estilo de Animação

| Contexto | Animação | Por que |
|---------|-----------|-----|
| Navegação hierárquica (lista → detalhe) | `nav-forward` / `nav-back` com chave de tipo | Comunica profundidade espacial |
| Navegação lateral (aba-a-aba) | `<ViewTransition>` sem chave (fade) ou `default="none"` | Não há profundidade para comunicar |
| Revelação Suspense | props de string `enter`/`exit` | Conteúdo chegando |
| Revalidação / atualização em segundo plano | `default="none"` | Silencioso — nenhuma animação necessária |

Reserve slides direcionais para navegação hierárquica (lista → detalhe) e sequências ordenadas (foto anterior/próxima, carrossel, resultados paginados). Para sequências ordenadas, a direção comunica posição: "próximo" desliza da direita, "anterior" da esquerda. Navegação lateral/desordenada (aba-a-aba) não deve usar slides direcionais — implica falsamente profundidade espacial.

---

## Disponibilidade

- **Next.js:** Não instale `react@canary` — o App Router já empacota React canary internamente. `ViewTransition` funciona pronta. `npm ls react` pode mostrar uma versão estável; isso é esperado.
- **Sem Next.js:** Instale `react@canary react-dom@canary` (`ViewTransition` não está no React estável).
- Suporte do navegador: Chromium 111+, Firefox 144+, Safari 18.2+. Degradação graciosa em navegadores não suportados.

---

## Fluxo de Implementação

Ao adicionar transições de view a um app existente, **siga `references/implementation.md` passo a passo.** Comece com a auditoria — não pule. Copie as receitas CSS de `references/css-recipes.md` para a folha de estilos global — não escreva seu próprio CSS de animação.

---

## Conceitos Principais

### O Componente `<ViewTransition>`

```jsx
import { ViewTransition } from 'react';

<ViewTransition>
  <Component />
</ViewTransition>
```

React auto-atribui um `view-transition-name` único e chama `document.startViewTransition` nos bastidores. Nunca chame `startViewTransition` você mesmo.

### Gatilhos de Animação

| Gatilho | Quando dispara |
|---------|--------------|
| **enter** | `<ViewTransition>` primeiro inserido durante uma Transição |
| **exit** | `<ViewTransition>` primeiro removido durante uma Transição |
| **update** | Mutações DOM dentro de um `<ViewTransition>`. Com VTs aninhados, mutação aplica à mais interna |
| **share** | VT nomeado desmonta e outro com mesmo `name` monta na mesma Transição |

Apenas `startTransition`, `useDeferredValue`, ou `Suspense` ativam VTs. `setState` comum não anima.

### Regra de Colocação Crítica

`<ViewTransition>` apenas ativa enter/exit se aparecer **antes de qualquer nó DOM**:

```jsx
// Funciona
<ViewTransition enter="auto" exit="auto">
  <div>Conteúdo</div>
</ViewTransition>

// Quebrado — div envolve o VT, suprimindo enter/exit
<div>
  <ViewTransition enter="auto" exit="auto">
    <div>Conteúdo</div>
  </ViewTransition>
</div>
```

---

## Estilizando com Classes de View Transition

### Props

Valores: `"auto"` (cross-fade do navegador), `"none"` (desabilitado), `"nome-da-classe"` (CSS customizado), ou `{ [tipo]: valor }` para animações específicas por tipo.

```jsx
<ViewTransition default="none" enter="slide-in" exit="slide-out" share="morph" />
```

Se `default` for `"none"`, todos os gatilhos estão desligados a menos explicitamente listados.

### Pseudo-elementos CSS

- `::view-transition-old(.classe)` — snapshot de saída
- `::view-transition-new(.classe)` — snapshot de entrada
- `::view-transition-group(.classe)` — contêiner
- `::view-transition-image-pair(.classe)` — par antigo + novo

Veja `references/css-recipes.md` para receitas de animação prontas.

---

## Tipos de Transição

Marque transições com `addTransitionType` para que VTs escolham diferentes animações com base no contexto. Chame múltiplas vezes para empilhar tipos — diferentes VTs na árvore reagem a tipos diferentes:

```jsx
startTransition(() => {
  addTransitionType('nav-forward');
  addTransitionType('select-item');
  router.push('/detail/1');
});
```

Passe um objeto para mapear tipos a classes CSS. Funciona em `enter`, `exit`, **e** `share`:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'slide-from-right', 'nav-back': 'slide-from-left', default: 'none' }}
  exit={{ 'nav-forward': 'slide-to-left', 'nav-back': 'slide-to-right', default: 'none' }}
  share={{ 'nav-forward': 'morph-forward', 'nav-back': 'morph-back', default: 'morph' }}
  default="none"
>
  <Page />
</ViewTransition>
```

`enter` e `exit` não precisam ser simétricos. Por exemplo, desvanece entrada mas desliza saída direcionalmente:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'fade-in', 'nav-back': 'fade-in', default: 'none' }}
  exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
  default="none"
>
```

**TypeScript:** `ViewTransitionClassPerType` requer uma chave `default` no objeto.

Para apps com múltiplas páginas, extraia o VT chaveado por tipo em um wrapper reutilizável:

```jsx
export function DirectionalTransition({ children }: { children: React.ReactNode }) {
  return (
    <ViewTransition
      enter={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
      exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
      default="none"
    >
      {children}
    </ViewTransition>
  );
}
```

### `router.back()` e Botão Voltar do Navegador

`router.back()` e os botões voltar/avançar do navegador não **disparam** transições de view (`popstate` é síncrono, incompatível com `startViewTransition`). Use `router.push()` com uma URL explícita em vez disso.

### Tipos e Suspense

Tipos estão disponíveis durante navegação mas **não** durante revelações Subsequentes de Suspense (transições separadas, sem tipo). Use mapas de tipo para enter/exit de nível de página; use props de string simples para revelações Suspense.

---

## Transições de Elemento Compartilhado

Mesmo `name` em dois VTs — um desmontando, outro montando — cria um morph de elemento compartilhado:

```jsx
<ViewTransition name="hero-image">
  <img src="/thumb.jpg" onClick={() => startTransition(() => onSelect())} />
</ViewTransition>

// Na outra view — mesmo name
<ViewTransition name="hero-image">
  <img src="/full.jpg" />
</ViewTransition>
```

- Apenas um VT com determinado `name` pode estar montado por vez — use nomes únicos (`photo-${id}`). Cuidado com componentes reutilizáveis: se um componente com VT nomeado for renderizado em um modal/popover *e* em uma página, ambos montam simultaneamente e quebram o morph. Ou torne o nome condicional (via prop) ou mova o VT nomeado do componente compartilhado para o consumidor específico.
- `share` tem precedência sobre `enter`/`exit`. Pense em cada caminho de navegação: quando nenhum par correspondente se forma (p. ex., a página de destino não tem o mesmo name), `enter`/`exit` dispara em vez disso. Considere se o elemento precisa de uma animação de fallback para esses caminhos.
- Nunca use fade-out de saída em páginas com morphs compartilhados — use um slide direcional em vez disso.

---

## Padrões Comuns

### Enter/Exit

```jsx
{show && (
  <ViewTransition enter="fade-in" exit="fade-out"><Panel /></ViewTransition>
)}
```

### Reordenação de Lista

```jsx
{items.map(item => (
  <ViewTransition key={item.id}><ItemCard item={item} /></ViewTransition>
))}
```

Dispare dentro de `startTransition`. Evite wrappers `<div>` entre lista e VT.

### Composição de Elementos Compartilhados com Identidade de Lista

Elementos compartilhados e identidade de lista são preocupações independentes — não confunda um com o outro. Quando um item de lista contém um elemento compartilhado (p. ex., uma imagem que morfa em uma visualização de detalhes), use dois limites `<ViewTransition>` aninhados:

```jsx
{items.map(item => (
  <ViewTransition key={item.id}>                                      {/* identidade de lista */}
    <Link href={`/items/${item.id}`}>
      <ViewTransition name={`item-image-${item.id}`} share="morph">   {/* elemento compartilhado */}
        <Image src={item.image} />
      </ViewTransition>
      <p>{item.name}</p>
    </Link>
  </ViewTransition>
))}
```

O VT externo lida com animações de reordenação/entrada de lista. O VT interno lida com o morph de elemento compartilhado entre rotas. Perder qualquer camada significa que aquela animação silenciosamente não acontece.

### Forçar Re-Entrada com `key`

```jsx
<ViewTransition key={searchParams.toString()} enter="slide-up" default="none">
  <ResultsGrid />
</ViewTransition>
```

**Cuidado:** Se envolver `<Suspense>`, alterar `key` remonta o limite e refaz busca.

### Fallback do Suspense para Conteúdo

Cross-fade simples:
```jsx
<ViewTransition>
  <Suspense fallback={<Skeleton />}><Content /></Suspense>
</ViewTransition>
```

Revelação direcional:
```jsx
<Suspense fallback={<ViewTransition exit="slide-down"><Skeleton /></ViewTransition>}>
  <ViewTransition enter="slide-up" default="none"><Content /></ViewTransition>
</Suspense>
```

Para mais padrões, veja `references/patterns.md`.

---

## Como Múltiplos VTs Interagem

Todo VT correspondente ao gatilho dispara simultaneamente em um único `document.startViewTransition`. VTs em **diferentes** transições (navegação vs posterior resolução de Suspense) não competem.

### Use `default="none"` Generosamente

Sem ele, todo VT dispara o cross-fade do navegador em **cada** transição — resolução de Suspense, atualizações de `useDeferredValue`, revalidações em segundo plano. Sempre use `default="none"` e habilite explicitamente apenas gatilhos desejados.

### Dois Padrões Coexistem

**Padrão A — Slides direcionais:** VT chaveado por tipo em cada página, dispara durante navegação.
**Padrão B — Revelações de Suspense:** Props de string simples, dispara quando os dados carregam (sem tipo).

Eles coexistem porque disparam em momentos diferentes. `default="none"` em ambos evita interferência cruzada. Sempre pareie `enter` com `exit`. Coloque VTs direcionais em componentes de página, não em layouts.

### Limitação de VT Aninhado

Quando um VT pai sai, VTs aninhados dentro dele **não** disparam seus próprios enter/exit — apenas o VT mais externo anima. Animações staggerizadas por item durante navegação de página não são possíveis hoje. Veja [react#36135](https://github.com/facebook/react/pull/36135) para uma correção experimental de opt-in.

---

## Integração com Next.js

Para configuração Next.js (flag `experimental.viewTransition`, prop `transitionTypes` em `next/link`, padrões do App Router, detalhes de Componentes de Servidor), veja `references/nextjs.md`.

---

## Acessibilidade

Sempre adicione o CSS de movimento reduzido de `references/css-recipes.md` à sua folha de estilos global.

---

## Arquivos de Referência

- **`references/implementation.md`** — Fluxo de implementação passo a passo.
- **`references/patterns.md`** — Padrões, tempo de animação, API de eventos, solução de problemas.
- **`references/css-recipes.md`** — Receitas de animação CSS prontas para uso.
- **`references/nextjs.md`** — Padrões do App Router Next.js e detalhes de Componentes de Servidor.

## Documento Completo Compilado

Para o guia completo com todos os arquivos de referência expandidos: `AGENTS.md`
