---
name: vercel-react-view-transitions
description: "Use ao adicionar transições de página, animações de mudança de rota ou de elemento compartilhado em React/Next.js com a View Transition API (o componente ViewTransition)."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Transições de Vista do React

Anime entre estados da UI usando o `document.startViewTransition` nativo do navegador. Declare *o quê* com `<ViewTransition>`, dispare *quando* com `startTransition` / `useDeferredValue` / `Suspense`, controle *como* com classes CSS. Navegadores sem suporte pulam as animações graciosamente.

## Quando Animar

Cada `<ViewTransition>` deve comunicar um relacionamento espacial ou continuidade. Se você não conseguir articular o que ele comunica, não o adicione.

Implemente **todos** os padrões aplicáveis desta lista, nesta ordem:

| Prioridade | Padrão | O que comunica |
|------------|--------|----------------|
| 1 | **Elemento compartido** (`name`) | "Mesma coisa — indo mais fundo" |
| 2 | **Revelação de Suspense** | "Dados carregados" |
| 3 | **Identidade de lista** (`key` por item) | "Mesmos itens, novo arranjo" |
| 4 | **Mudança de estado** (`enter`/`exit`) | "Algo apareceu/sumiu" |
| 5 | **Mudança de rota** (nível de layout) | "Indo para um lugar novo" |

Esta é uma ordem de implementação, não uma lista "escolha um". Implemente cada padrão que caiba no app. Pule apenas um padrão se o app não tiver caso de uso para ele.

### Escolha do Estilo de Animação

| Contexto | Animação | Por que |
|----------|----------|---------|
| Navegação hierárquica (lista → detalhe) | `nav-forward` / `nav-back` com chave de tipo | Comunica profundidade espacial |
| Navegação lateral (aba para aba) | `<ViewTransition>` simples (desvanecimento) ou `default="none"` | Não há profundidade a comunicar |
| Revelação de Suspense | Props de string `enter`/`exit` | Conteúdo chegando |
| Revalidação / atualização em segundo plano | `default="none"` | Silencioso — nenhuma animação necessária |

Reserve slides direcionais para navegação hierárquica (lista → detalhe) e sequências ordenadas (foto anterior/próxima, carrossel, resultados paginados). Para sequências ordenadas, a direção comunica posição: "próximo" desliza da direita, "anterior" da esquerda. Navegação lateral/desordenada (aba para aba) não deve usar slides direcionais — implica falsamente profundidade espacial.

---

## Disponibilidade

- **Next.js:** Não instale **`react@canary`** — o App Router já inclui React canary internamente. `ViewTransition` funciona fora da caixa. `npm ls react` pode mostrar uma versão de aparência estável; isso é esperado.
- **Sem Next.js:** Instale `react@canary react-dom@canary` (`ViewTransition` não está no React estável).
- Suporte do navegador: Chromium 111+, Firefox 144+, Safari 18.2+. Degrava graciosamente em navegadores não suportados.

---

## Fluxo de Implementação

Ao adicionar transições de vista a um app existente, **siga `references/implementation.md` passo a passo.** Comece com a auditoria — não pule. Copie as receitas de CSS de `references/css-recipes.md` para a folha de estilos global — não escreva seu próprio CSS de animação.

---

## Conceitos Fundamentais

### O Componente `<ViewTransition>`

```jsx
import { ViewTransition } from 'react';

<ViewTransition>
  <Component />
</ViewTransition>
```

O React atribui automaticamente um `view-transition-name` único e chama `document.startViewTransition` nos bastidores. Nunca chame `startViewTransition` você mesmo.

### Gatilhos de Animação

| Gatilho | Quando dispara |
|---------|---------------|
| **enter** | `<ViewTransition>` inserido pela primeira vez durante uma Transição |
| **exit** | `<ViewTransition>` removido pela primeira vez durante uma Transição |
| **update** | Mutações do DOM dentro de um `<ViewTransition>`. Com VTs aninhados, a mutação se aplica ao mais interno |
| **share** | Um VT nomeado desmonta e outro com o mesmo `name` monta na mesma Transição |

Apenas `startTransition`, `useDeferredValue` ou `Suspense` ativam VTs. `setState` comum não anima.

### Regra de Colocação Crítica

`<ViewTransition>` só ativa enter/exit se aparecer **antes de qualquer nó do DOM**:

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

## Estilo com Classes de Transição de Vista

### Props

Valores: `"auto"` (desvanecimento cruzado do navegador), `"none"` (desabilitado), `"class-name"` (CSS personalizado), ou `{ [type]: value }` para animações específicas por tipo.

```jsx
<ViewTransition default="none" enter="slide-in" exit="slide-out" share="morph" />
```

Se `default` for `"none"`, todos os gatilhos estão desativados a menos que listados explicitamente.

### Pseudoclasses CSS

- `::view-transition-old(.class)` — snapshot de saída
- `::view-transition-new(.class)` — snapshot de entrada
- `::view-transition-group(.class)` — contêiner
- `::view-transition-image-pair(.class)` — par antigo + novo

Consulte `references/css-recipes.md` para receitas de animação prontas para uso.

---

## Tipos de Transição

Marque transições com `addTransitionType` para que VTs escolham diferentes animações com base no contexto. Chame várias vezes para empilhar tipos — diferentes VTs na árvore reagem a tipos diferentes:

```jsx
startTransition(() => {
  addTransitionType('nav-forward');
  addTransitionType('select-item');
  router.push('/detail/1');
});
```

Passe um objeto para mapear tipos para classes CSS. Funciona em `enter`, `exit` **e** `share`:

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

`enter` e `exit` não precisam ser simétricos. Por exemplo, desvanecimento de entrada mas slide direcional de saída:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'fade-in', 'nav-back': 'fade-in', default: 'none' }}
  exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
  default="none"
>
```

**TypeScript:** `ViewTransitionClassPerType` requer uma chave `default` no objeto.

Para apps com múltiplas páginas, extraia o VT com chave de tipo em um envoltório reutilizável:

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

`router.back()` e os botões voltar/avançar do navegador **não** disparam transições de vista (`popstate` é síncrono, incompatível com `startViewTransition`). Use `router.push()` com uma URL explícita em vez disso.

### Tipos e Suspense

Tipos estão disponíveis durante a navegação mas **não** durante revelações subsequentes de Suspense (transições separadas, sem tipo). Use mapas de tipo para enter/saída a nível de página; use props de string simples para revelações de Suspense.

---

## Transições de Elemento Compartido

O mesmo `name` em dois VTs — um desmontando, outro montando — cria uma morfologia de elemento compartido:

```jsx
<ViewTransition name="hero-image">
  <img src="/thumb.jpg" onClick={() => startTransition(() => onSelect())} />
</ViewTransition>

// Na outra visualização — mesmo nome
<ViewTransition name="hero-image">
  <img src="/full.jpg" />
</ViewTransition>
```

- Apenas um VT com um `name` dado pode estar montado por vez — use nomes únicos (`photo-${id}`). Fique atento a componentes reutilizáveis: se um componente com um VT nomeado for renderizado tanto em um modal/popover *e* em uma página, ambos montam simultaneamente e quebram a morfose. Ou torne o nome condicional (via prop) ou mova o VT nomeado fora do componente compartido para o consumidor específico.
- `share` tem precedência sobre `enter`/`exit`. Pense em cada caminho de navegação: quando nenhum par correspondente se forma (por exemplo, a página de destino não tem o mesmo nome), `enter`/`exit` dispara em vez disso. Considere se o elemento precisa de uma animação de fallback para esses caminhos.
- Nunca use uma saída de desvanecimento em páginas com morfoses compartilhadas — use um slide direcional em vez disso.

---

## Padrões Comuns

### Entrada/Saída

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

Disparador dentro de `startTransition`. Evite wrappers `<div>` entre lista e VT.

### Compor Elementos Compartidos com Identidade de Lista

Elementos compartidos e identidade de lista são preocupações independentes — não confunda uma com a outra. Quando um item de lista contém um elemento compartido (por exemplo, uma imagem que se transforma em uma visualização de detalhe), use dois limites `<ViewTransition>` aninhados:

```jsx
{items.map(item => (
  <ViewTransition key={item.id}>                                      {/* identidade de lista */}
    <Link href={`/items/${item.id}`}>
      <ViewTransition name={`item-image-${item.id}`} share="morph">   {/* elemento compartido */}
        <Image src={item.image} />
      </ViewTransition>
      <p>{item.name}</p>
    </Link>
  </ViewTransition>
))}
```

O VT externo lida com animações de reordenação/entrada de lista. O VT interno lida com a morfose de elemento compartido entre rotas. Faltar qualquer uma das camadas significa que essa animação silenciosamente não acontece.

### Forçar Reentrada com `key`

```jsx
<ViewTransition key={searchParams.toString()} enter="slide-up" default="none">
  <ResultsGrid />
</ViewTransition>
```

**Cuidado:** Se envolver `<Suspense>`, mudar `key` remonta o limite e refaz a busca.

### Reserva de Suspense para Conteúdo

Desvanecimento cruzado simples:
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

Para mais padrões, consulte `references/patterns.md`.

---

## Como Múltiplos VTs Interagem

Cada VT que corresponde ao gatilho dispara simultaneamente em um único `document.startViewTransition`. VTs em **diferentes** transições (navegação vs resolução posterior de Suspense) não competem.

### Use `default="none"` Generosamente

Sem isso, cada VT dispara o desvanecimento cruzado do navegador em **cada** transição — Suspense resolve, `useDeferredValue` atualiza, revalidações em segundo plano. Sempre use `default="none"` e habilite explicitamente apenas os gatilhos desejados.

### Dois Padrões Coexistem

**Padrão A — Slides direcionais:** VT com chave de tipo em cada página, dispara durante a navegação.
**Padrão B — Revelações de Suspense:** Props de string simples, dispara quando os dados carregam (sem tipo).

Eles coexistem porque disparam em momentos diferentes. `default="none"` em ambos evita interferência cruzada. Sempre emparelhe `enter` com `exit`. Coloque VTs direcionais em componentes de página, não em layouts.

### Limitação de VT Aninhado

Quando um VT pai sai, VTs aninhados dentro dele **não** disparam seu próprio enter/exit — apenas o VT mais externo anima. Animações escalonadas por item durante a navegação de página não são possíveis hoje. Consulte [react#36135](https://github.com/facebook/react/pull/36135) para uma correção experimental de opt-in.

---

## Integração com Next.js

Para configuração do Next.js (flag `experimental.viewTransition`, prop `transitionTypes` em `next/link`, padrões do App Router, detalhes de Componentes do Servidor), consulte `references/nextjs.md`.

---

## Acessibilidade

Adicione sempre o CSS de movimento reduzido de `references/css-recipes.md` à sua folha de estilos global.

---

## Arquivos de Referência

- **`references/implementation.md`** — Fluxo de implementação passo a passo.
- **`references/patterns.md`** — Padrões, tempo de animação, API de eventos, solução de problemas.
- **`references/css-recipes.md`** — Receitas de animação CSS prontas para uso.
- **`references/nextjs.md`** — Padrões do App Router do Next.js e detalhes de Componentes do Servidor.

## Documento Completo Compilado

Para o guia completo com todos os arquivos de referência expandidos: `AGENTS.md`
