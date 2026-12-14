---
name: vercel-react-view-transitions
description: "Use ao adicionar transições de página, animações de mudança de rota ou de elemento compartilhado em React/Next.js com a View Transition API (o componente ViewTransition)."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Transições de visualização em React

Anime entre estados da UI usando a `document.startViewTransition` nativa do navegador. Declare *o quê* com `<ViewTransition>`, dispare *quando* com `startTransition` / `useDeferredValue` / `Suspense`, controle *como* com classes CSS. Navegadores sem suporte ignoram as animações graciosamente.

## Quando animar

Todo `<ViewTransition>` deve comunicar uma relação espacial ou continuidade. Se você não consegue articular o que ele comunica, não o adicione.

Implemente **todos** os padrões aplicáveis desta lista, nesta ordem:

| Prioridade | Padrão | O que comunica |
|----------|---------|---------------------|
| 1 | **Elemento compartilhado** (`name`) | "A mesma coisa — indo mais fundo" |
| 2 | **Revelação por Suspense** | "Dados carregados" |
| 3 | **Identidade de lista** (`key` por item) | "Os mesmos itens, nova organização" |
| 4 | **Mudança de estado** (`enter`/`exit`) | "Algo apareceu/desapareceu" |
| 5 | **Mudança de rota** (em nível de layout) | "Indo para um novo lugar" |

Esta é uma ordem de implementação, não uma lista de "escolha um". Implemente todo padrão que se aplique ao aplicativo. Pule um padrão apenas se o aplicativo não tiver caso de uso para ele.

### Escolher o estilo de animação

| Contexto | Animação | Por quê |
|---------|-----------|-----|
| Navegação hierárquica (lista → detalhe) | `nav-forward` / `nav-back` indexado por tipo | Comunica profundidade espacial |
| Navegação lateral (de aba para aba) | `<ViewTransition>` simples (fade) ou `default="none"` | Sem profundidade a comunicar |
| Revelação por Suspense | props string `enter`/`exit` | Conteúdo chegando |
| Revalidação / atualização em segundo plano | `default="none"` | Silencioso — sem animação necessária |

Reserve deslizamentos direcionais para navegação hierárquica (lista → detalhe) e sequências ordenadas (foto anterior/próxima, carrossel, resultados paginados). Para sequências ordenadas, a direção comunica posição: "próxima" desliza da direita, "anterior" da esquerda. Navegação lateral/não ordenada (de aba para aba) não deve usar deslizamentos direcionais — ela implica falsamente profundidade espacial.

---

## Disponibilidade

- **Next.js:** Não instale `react@canary` — o App Router já empacota o React canary internamente. `ViewTransition` funciona direto da caixa. `npm ls react` pode mostrar uma versão com aparência estável; isso é esperado.
- **Sem Next.js:** Instale `react@canary react-dom@canary` (`ViewTransition` não está no React estável).
- Suporte dos navegadores: Chromium 111+, Firefox 144+, Safari 18.2+. Degradação graciosa em navegadores sem suporte.

---

## Fluxo de implementação

Ao adicionar transições de visualização a um aplicativo existente, **siga `references/implementation.md` passo a passo.** Comece pela auditoria — não a pule. Copie as receitas CSS de `references/css-recipes.md` para a folha de estilos global — não escreva seu próprio CSS de animação.

---

## Conceitos centrais

### O componente `<ViewTransition>`

```jsx
import { ViewTransition } from 'react';

<ViewTransition>
  <Component />
</ViewTransition>
```

O React atribui automaticamente um `view-transition-name` único e chama `document.startViewTransition` por trás das cortinas. Nunca chame `startViewTransition` você mesmo.

### Gatilhos de animação

| Gatilho | Quando dispara |
|---------|--------------|
| **enter** | `<ViewTransition>` inserido pela primeira vez durante uma Transition |
| **exit** | `<ViewTransition>` removido pela primeira vez durante uma Transition |
| **update** | Mutações no DOM dentro de um `<ViewTransition>`. Com VTs aninhadas, a mutação se aplica à mais interna |
| **share** | VT nomeada desmonta e outra com o mesmo `name` monta na mesma Transition |

Apenas `startTransition`, `useDeferredValue` ou `Suspense` ativam VTs. `setState` comum não anima.

### Regra crítica de posicionamento

`<ViewTransition>` só ativa enter/exit se aparecer **antes de qualquer nó do DOM**:

```jsx
// Works
<ViewTransition enter="auto" exit="auto">
  <div>Content</div>
</ViewTransition>

// Broken — div wraps the VT, suppressing enter/exit
<div>
  <ViewTransition enter="auto" exit="auto">
    <div>Content</div>
  </ViewTransition>
</div>
```

---

## Estilização com classes de View Transition

### Props

Valores: `"auto"` (cross-fade do navegador), `"none"` (desativado), `"class-name"` (CSS personalizado), ou `{ [type]: value }` para animações específicas por tipo.

```jsx
<ViewTransition default="none" enter="slide-in" exit="slide-out" share="morph" />
```

Se `default` for `"none"`, todos os gatilhos ficam desativados, a menos que listados explicitamente.

### Pseudo-elementos CSS

- `::view-transition-old(.class)` — snapshot de saída
- `::view-transition-new(.class)` — snapshot de entrada
- `::view-transition-group(.class)` — contêiner
- `::view-transition-image-pair(.class)` — par antigo + novo

Veja `references/css-recipes.md` para receitas de animação prontas para uso.

---

## Tipos de transição

Marque as transições com `addTransitionType` para que as VTs possam escolher animações diferentes conforme o contexto. Chame-o várias vezes para empilhar tipos — VTs diferentes na árvore reagem a tipos diferentes:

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

`enter` e `exit` não precisam ser simétricos. Por exemplo, fade de entrada mas deslize direcional de saída:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'fade-in', 'nav-back': 'fade-in', default: 'none' }}
  exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
  default="none"
>
```

**TypeScript:** `ViewTransitionClassPerType` exige uma chave `default` no objeto.

Para aplicativos com várias páginas, extraia a VT indexada por tipo em um wrapper reutilizável:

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

### `router.back()` e o botão voltar do navegador

`router.back()` e os botões voltar/avançar do navegador **não** disparam transições de visualização (`popstate` é síncrono, incompatível com `startViewTransition`). Use `router.push()` com uma URL explícita.

### Tipos e Suspense

Os tipos estão disponíveis durante a navegação, mas **não** durante revelações subsequentes do Suspense (transições separadas, sem tipo). Use mapas de tipo para enter/exit em nível de página; use props string simples para revelações do Suspense.

---

## Transições de elemento compartilhado

O mesmo `name` em duas VTs — uma desmontando, outra montando — cria um morph de elemento compartilhado:

```jsx
<ViewTransition name="hero-image">
  <img src="/thumb.jpg" onClick={() => startTransition(() => onSelect())} />
</ViewTransition>

// On the other view — same name
<ViewTransition name="hero-image">
  <img src="/full.jpg" />
</ViewTransition>
```

- Apenas uma VT com um dado `name` pode estar montada por vez — use nomes únicos (`photo-${id}`). Atenção a componentes reutilizáveis: se um componente com uma VT nomeada for renderizado tanto em um modal/popover *quanto* em uma página, ambos montam simultaneamente e quebram o morph. Ou torne o nome condicional (via prop) ou mova a VT nomeada para fora do componente compartilhado, para o consumidor específico.
- `share` tem precedência sobre `enter`/`exit`. Pense em cada caminho de navegação: quando nenhum par correspondente se forma (por exemplo, a página de destino não tem o mesmo nome), `enter`/`exit` dispara em vez disso. Considere se o elemento precisa de uma animação de fallback para esses caminhos.
- Nunca use fade-out de saída em páginas com morphs compartilhados — use um deslize direcional.

---

## Padrões comuns

### Enter/Exit

```jsx
{show && (
  <ViewTransition enter="fade-in" exit="fade-out"><Panel /></ViewTransition>
)}
```

### Reordenação de lista

```jsx
{items.map(item => (
  <ViewTransition key={item.id}><ItemCard item={item} /></ViewTransition>
))}
```

Dispare dentro de `startTransition`. Evite `<div>`s wrapper entre a lista e a VT.

### Composição de elementos compartilhados com identidade de lista

Elementos compartilhados e identidade de lista são preocupações independentes — não confunda um com o outro. Quando um item de lista contém um elemento compartilhado (por exemplo, uma imagem que se transforma em uma visualização de detalhe), use dois limites `<ViewTransition>` aninhados:

```jsx
{items.map(item => (
  <ViewTransition key={item.id}>                                      {/* list identity */}
    <Link href={`/items/${item.id}`}>
      <ViewTransition name={`item-image-${item.id}`} share="morph">   {/* shared element */}
        <Image src={item.image} />
      </ViewTransition>
      <p>{item.name}</p>
    </Link>
  </ViewTransition>
))}
```

A VT externa trata a reordenação/animação de entrada da lista. A VT interna trata o morph do elemento compartilhado entre rotas. Faltar a qualquer camada significa que essa animação simplesmente não acontece.

### Forçar reentrada com `key`

```jsx
<ViewTransition key={searchParams.toString()} enter="slide-up" default="none">
  <ResultsGrid />
</ViewTransition>
```

**Cuidado:** Ao envolver um `<Suspense>`, mudar `key` remonta o limite e busca novamente.

### Fallback de Suspense para conteúdo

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

## Como várias VTs interagem

Toda VT que corresponde ao gatilho dispara simultaneamente em um único `document.startViewTransition`. VTs em transições **diferentes** (navegação vs. resolução posterior do Suspense) não competem.

### Use `default="none"` liberalmente

Sem isso, toda VT dispara o cross-fade do navegador em **toda** transição — resoluções de Suspense, atualizações de `useDeferredValue`, revalidações em segundo plano. Sempre use `default="none"` e habilite explicitamente apenas os gatilhos desejados.

### Dois padrões coexistem

**Padrão A — Deslizamentos direcionais:** VT indexada por tipo em cada página, dispara durante a navegação.
**Padrão B — Revelações por Suspense:** props string simples, dispara quando os dados carregam (sem tipo).

Eles coexistem porque disparam em momentos diferentes. `default="none"` em ambos evita interferência cruzada. Sempre emparelhe `enter` com `exit`. Coloque VTs direcionais em componentes de página, não em layouts.

### Limitação de VT aninhadas

Quando uma VT pai sai, VTs aninhadas dentro dela **não** disparam seu próprio enter/exit — apenas a VT mais externa anima. Animações escalonadas por item durante a navegação de página não são possíveis hoje. Veja [react#36135](https://github.com/facebook/react/pull/36135) para uma correção experimental opt-in.

---

## Integração com Next.js

Para a configuração do Next.js (flag `experimental.viewTransition`, prop `transitionTypes` em `next/link`, padrões do App Router, Server Components), veja `references/nextjs.md`.

---

## Acessibilidade

Sempre adicione o CSS de movimento reduzido de `references/css-recipes.md` à sua folha de estilos global.

---

## Arquivos de referência

- **`references/implementation.md`** — Fluxo de implementação passo a passo.
- **`references/patterns.md`** — Padrões, tempo de animação, API de eventos, solução de problemas.
- **`references/css-recipes.md`** — Receitas de animação CSS prontas para uso.
- **`references/nextjs.md`** — Padrões do Next.js App Router e detalhes de Server Component.

## Documento completo compilado

Para o guia completo com todos os arquivos de referência expandidos: `AGENTS.md`
