---
name: vercel-react-view-transitions
description: "Use ao adicionar transições de página, animações de mudança de rota ou elementos compartilhados em React/Next.js com a View Transition API (o componente ViewTransition)."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# React View Transitions

Anime entre estados de UI usando o `document.startViewTransition` nativo do navegador. Declare *o quê* com `<ViewTransition>`, dispare *quando* com `startTransition` / `useDeferredValue` / `Suspense`, controle *como* com classes CSS. Navegadores não suportados pulam animações graciosamente.

## Quando Animar

Todo `<ViewTransition>` deve comunicar uma relação espacial ou continuidade. Se você não consegue articular o que comunica, não adicione.

Implemente **todos** os padrões aplicáveis desta lista, nesta ordem:

| Prioridade | Padrão | O que comunica |
|----------|---------|---------------------|
| 1 | **Elemento compartilhado** (`name`) | "Mesma coisa — indo mais fundo" |
| 2 | **Revelação Suspense** | "Dados carregados" |
| 3 | **Identidade de lista** (por-item `key`) | "Mesmos itens, novo arranjo" |
| 4 | **Mudança de estado** (`enter`/`exit`) | "Algo apareceu/desapareceu" |
| 5 | **Mudança de rota** (nível layout) | "Indo para um novo lugar" |

Esta é uma ordem de implementação, não uma lista "escolha um". Implemente todo padrão que se encaixe no app. Pule um padrão apenas se o app não tiver caso de uso para ele.

### Escolhendo Estilo de Animação

| Contexto | Animação | Por que |
|---------|-----------|-----|
| Navegação hierárquica (lista → detalhe) | `nav-forward` / `nav-back` tipados | Comunica profundidade espacial |
| Navegação lateral (tab-para-tab) | `<ViewTransition>` simples (fade) ou `default="none"` | Sem profundidade para comunicar |
| Revelação Suspense | props string `enter`/`exit` | Conteúdo chegando |
| Revalidação / refresh em background | `default="none"` | Silencioso — sem animação necessária |

Reserve slides direcionais para navegação hierárquica (lista → detalhe) e sequências ordenadas (prev/next foto, carrossel, resultados paginados). Para sequências ordenadas, a direção comunica posição: "próximo" desliza da direita, "anterior" da esquerda. Navegação lateral/não ordenada (tab-para-tab) não deve usar slides direcionais — implica falsamente profundidade espacial.

---

## Disponibilidade

- **Next.js:** **Não** instale `react@canary` — o App Router já empacota React canary internamente. `ViewTransition` funciona out of the box. `npm ls react` pode mostrar versão estável; isso é esperado.
- **Sem Next.js:** Instale `react@canary react-dom@canary` (`ViewTransition` não está no React estável).
- Suporte do navegador: Chromium 111+, Firefox 144+, Safari 18.2+. Degradação graciosa em navegadores não suportados.

---

## Fluxo de Implementação

Ao adicionar view transitions a um app existente, **siga `references/implementation.md` passo a passo.** Comece com a auditoria — não a pule. Copie as receitas CSS de `references/css-recipes.md` para a stylesheet global — não escreva seu próprio CSS de animação.

---

## Conceitos Fundamentais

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
| **enter** | `<ViewTransition>` primeiro inserido durante uma Transition |
| **exit** | `<ViewTransition>` primeiro removido durante uma Transition |
| **update** | Mutações DOM dentro de um `<ViewTransition>`. Com VTs aninhadas, mutação aplica à mais interna |
| **share** | VT nomeado desmonta e outro com mesmo `name` monta na mesma Transition |

Apenas `startTransition`, `useDeferredValue` ou `Suspense` ativam VTs. `setState` regular não anima.

### Regra Crítica de Posicionamento

`<ViewTransition>` só ativa enter/exit se aparece **antes de quaisquer nós DOM**:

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

## Estilização com Classes de View Transition

### Props

Valores: `"auto"` (cross-fade do navegador), `"none"` (desabilitado), `"nome-classe"` (CSS customizado), ou `{ [tipo]: valor }` para animações específicas por tipo.

```jsx
<ViewTransition default="none" enter="slide-in" exit="slide-out" share="morph" />
```

Se `default` for `"none"`, todos gatilhos ficam desligados a menos que listados explicitamente.

### Pseudo-elementos CSS

- `::view-transition-old(.classe)` — snapshot de saída
- `::view-transition-new(.classe)` — snapshot de entrada
- `::view-transition-group(.classe)` — container
- `::view-transition-image-pair(.classe)` — par old + new

Veja `references/css-recipes.md` para receitas de animação prontas para uso.

---

## Tipos de Transição

Marque transições com `addTransitionType` para que VTs possam escolher animações diferentes baseadas em contexto. Chame múltiplas vezes para empilhar tipos — VTs diferentes na árvore reagem a tipos diferentes:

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

`enter` e `exit` não precisam ser simétricos. Por exemplo, fade in mas slide out direcional:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'fade-in', 'nav-back': 'fade-in', default: 'none' }}
  exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
  default="none"
>
```

**TypeScript:** `ViewTransitionClassPerType` requer chave `default` no objeto.

Para apps com múltiplas páginas, extraia o VT tipado por tipo em um wrapper reutilizável:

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

`router.back()` e os botões voltar/avançar do navegador **não** disparam view transitions (`popstate` é síncrono, incompatível com `startViewTransition`). Use `router.push()` com URL explícita em vez disso.

### Tipos e Suspense

Tipos estão disponíveis durante navegação mas **não** durante revelações Suspense subsequentes (transições separadas, sem tipo). Use mapas de tipo para enter/exit de nível de página; use props string simples para revelações Suspense.

---

## Transições de Elemento Compartilhado

Mesmo `name` em duas VTs — uma desmontando, uma montando — cria morph de elemento compartilhado:

```jsx
<ViewTransition name="hero-image">
  <img src="/thumb.jpg" onClick={() => startTransition(() => onSelect())} />
</ViewTransition>

// Na outra view — mesmo name
<ViewTransition name="hero-image">
  <img src="/full.jpg" />
</ViewTransition>
```

- Apenas uma VT com um dado `name` pode estar montada por vez — use names únicos (`photo-${id}`). Cuidado com componentes reutilizáveis: se um componente com VT nomeado é renderizado tanto em modal/popover *quanto* em página, ambos montam simultaneamente e quebram o morph. Ou torne o name condicional (via prop) ou mova o VT nomeado para fora do componente compartilhado no consumidor específico.
- `share` tem precedência sobre `enter`/`exit`. Pense em cada caminho de navegação: quando nenhum par correspondente forma (ex., página alvo não tem o mesmo name), `enter`/`exit` dispara em vez disso. Considere se o elemento precisa animação de fallback para esses caminhos.
- Nunca use fade-out exit em páginas com morphs compartilhados — use slide direcional em vez disso.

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

Disparar dentro de `startTransition`. Evite `<div>`s wrapper entre lista e VT.

### Compondo Elementos Compartilhados com Identidade de Lista

Elementos compartilhados e identidade de lista são preocupações independentes — não confunda uma com a outra. Quando um item de lista contém um elemento compartilhado (ex., imagem que morpha para view de detalhe), use dois limites `<ViewTransition>` aninhados:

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

O VT externo lida com animações de reordenação/enter de lista. O VT interno lida com morph cross-route de elemento compartilhado. Faltar qualquer camada significa que aquela animação silenciosamente não acontece.

### Forçar Re-Enter com `key`

```jsx
<ViewTransition key={searchParams.toString()} enter="slide-up" default="none">
  <ResultsGrid />
</ViewTransition>
```

**Cuidado:** Se envolvendo `<Suspense>`, mudar `key` remonta o boundary e refaz fetch.

### Fallback Suspense para Conteúdo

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

## Como Múltiplas VTs Interagem

Toda VT correspondente ao gatilho dispara simultaneamente em um único `document.startViewTransition`. VTs em transições **diferentes** (navegação vs posterior Suspense resolve) não competem.

### Use `default="none"` Liberalmente

Sem ele, toda VT dispara o cross-fade do navegador em **toda** transição — Suspense resolve, `useDeferredValue` updates, revalidações em background. Sempre use `default="none"` e habilite explicitamente apenas gatilhos desejados.

### Dois Padrões Coexistem

**Padrão A — Slides direcionais:** VT tipado por tipo em cada página, dispara durante navegação.
**Padrão B — Revelações Suspense:** Props string simples, dispara quando dados carregam (sem tipo).

Eles coexistem porque disparam em momentos diferentes. `default="none"` em ambos previne interferência cruzada. Sempre pareie `enter` com `exit`. Coloque VTs direcionais em componentes de página, não layouts.

### Limitação de VT Aninhada

Quando um VT pai sai, VTs aninhados dentro dele **não** disparam seus próprios enter/exit — apenas o VT mais externo anima. Animações escalonadas por-item durante navegação de página não são possíveis hoje. Veja [react#36135](https://github.com/facebook/react/pull/36135) para um fix experimental opt-in.

---

## Integração Next.js

Para setup Next.js (`experimental.viewTransition` flag, prop `transitionTypes` em `next/link`, padrões App Router, Server Components), veja `references/nextjs.md`.

---

## Acessibilidade

Sempre adicione o CSS de reduced motion de `references/css-recipes.md` à sua stylesheet global.

---

## Arquivos de Referência

- **`references/implementation.md`** — Fluxo de implementação passo a passo.
- **`references/patterns.md`** — Padrões, timing de animação, events API, troubleshooting.
- **`references/css-recipes.md`** — Receitas de animação CSS prontas para uso.
- **`references/nextjs.md`** — Padrões Next.js App Router e detalhes de Server Component.

## Documento Compilado Completo

Para o guia completo com todos os arquivos de referência expandidos: `AGENTS.md`
