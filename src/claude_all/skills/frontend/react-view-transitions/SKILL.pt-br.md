---
name: vercel-react-view-transitions
description: "Use ao adicionar transições de página, animações de mudança de rota ou de elementos compartilhados no React/Next.js com a View Transition API (o componente ViewTransition)."
license: MIT
metadata:
  author: vercel
  version: "1.0.0"
---

# Transições de visualização no React

Anime entre estados da UI usando o `document.startViewTransition` nativo do navegador. Declare *o quê* com `<ViewTransition>`, dispare *quando* com `startTransition` / `useDeferredValue` / `Suspense`, controle *como* com classes CSS. Navegadores sem suporte pulam as animações graciosamente.

## Quando animar

Cada `<ViewTransition>` deve comunicar uma relação espacial ou continuidade. Se você não consegue articular o que ele comunica, não o adicione.

Implemente **todos** os padrões aplicáveis desta lista, nesta ordem:

| Prioridade | Padrão | O que comunica |
|----------|---------|---------------------|
| 1 | **Elemento compartilhado** (`name`) | "A mesma coisa — indo mais fundo" |
| 2 | **Revelação por Suspense** | "Dados carregados" |
| 3 | **Identidade de lista** (`key` por item) | "Os mesmos itens, nova disposição" |
| 4 | **Mudança de estado** (`enter`/`exit`) | "Algo apareceu/desapareceu" |
| 5 | **Mudança de rota** (nível de layout) | "Indo para um novo lugar" |

Esta é uma ordem de implementação, não uma lista de "escolha um". Implemente cada padrão que caiba no app. Pule um padrão somente se o app não tiver caso de uso para ele.

### Escolhendo o estilo da animação

| Contexto | Animação | Por quê |
|---------|-----------|-----|
| Navegação hierárquica (lista → detalhe) | `nav-forward` / `nav-back` indexados por tipo | Comunica profundidade espacial |
| Navegação lateral (aba → aba) | `<ViewTransition>` puro (fade) ou `default="none"` | Sem profundidade a comunicar |
| Revelação por Suspense | Props `enter`/`exit` como string | Conteúdo chegando |
| Revalidação / atualização em segundo plano | `default="none"` | Silencioso — sem animação necessária |

Reserve slides direcionais para navegação hierárquica (lista → detalhe) e sequências ordenadas (foto anterior/próxima, carrossel, resultados paginados). Para sequências ordenadas, a direção comunica posição: "próximo" desliza da direita, "anterior" da esquerda. Navegação lateral/não ordenada (aba → aba) não deve usar slides direcionais — isso implica falsamente profundidade espacial.

---

## Disponibilidade

- **Next.js:** Não instale `react@canary` — o App Router já embute o React canary internamente. O `ViewTransition` funciona de primeira. `npm ls react` pode mostrar uma versão com aparência estável; isso é esperado.
- **Sem Next.js:** Instale `react@canary react-dom@canary` (o `ViewTransition` não está no React estável).
- Suporte dos navegadores: Chromium 111+, Firefox 144+, Safari 18.2+. Degradação graciosa em navegadores sem suporte.

---

## Fluxo de implementação

Ao adicionar view transitions a um app existente, **siga `references/implementation.md` passo a passo.** Comece pela auditoria — não a pule. Copie as receitas CSS de `references/css-recipes.md` para a folha de estilos global — não escreva seu próprio CSS de animação.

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
| **share** | Uma VT nomeada desmonta e outra com o mesmo `name` monta na mesma Transition |

Somente `startTransition`, `useDeferredValue` ou `Suspense` ativam VTs. `setState` comum não anima.

### Regra crítica de posicionamento

`<ViewTransition>` só ativa enter/exit se aparecer **antes de quaisquer nós do DOM**:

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

## Estilizando com classes de view transition

### Props

Valores: `"auto"` (cross-fade do navegador), `"none"` (desativado), `"class-name"` (CSS personalizado), ou `{ [type]: value }` para animações específicas por tipo.

```jsx
<ViewTransition default="none" enter="slide-in" exit="slide-out" share="morph" />
```

Se `default` for `"none"`, todos os gatilhos ficam desligados, salvo lista explícita.

### Pseudo-elementos CSS

- `::view-transition-old(.class)` — snapshot de saída
- `::view-transition-new(.class)` — snapshot de entrada
- `::view-transition-group(.class)` — contêiner
- `::view-transition-image-pair(.class)` — par antigo + novo

Veja `references/css-recipes.md` para receitas de animação prontas para uso.

---

## Tipos de transição

Marque transições com `addTransitionType` para que as VTs escolham animações diferentes conforme o contexto. Chame várias vezes para empilhar tipos — VTs diferentes na árvore reagem a tipos diferentes:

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

`enter` e `exit` não precisam ser simétricos. Por exemplo, entre com fade e saia com slide direcional:

```jsx
<ViewTransition
  enter={{ 'nav-forward': 'fade-in', 'nav-back': 'fade-in', default: 'none' }}
  exit={{ 'nav-forward': 'nav-forward', 'nav-back': 'nav-back', default: 'none' }}
  default="none"
>
```

**TypeScript:** `ViewTransitionClassPerType` exige uma chave `default` no objeto.

Para apps com várias páginas, extraia a VT indexada por tipo para um wrapper reutilizável:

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

`router.back()` e os botões voltar/avançar do navegador **não** disparam view transitions (`popstate` é síncrono, incompatível com `startViewTransition`). Use `router.push()` com uma URL explícita.

### Tipos e Suspense

Os tipos estão disponíveis durante a navegação, mas **não** durante revelações subsequentes por Suspense (transições separadas, sem tipo). Use mapas de tipos para enter/exit no nível da página; use props simples como string para revelações por Suspense.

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

- Somente uma VT com um dado `name` pode estar montada por vez — use nomes únicos (`photo-${id}`). Atenção a componentes reutilizáveis: se um componente com uma VT nomeada é renderizado em um modal/popover *e* em uma página, ambas montam simultaneamente e quebram o morph. Ou torne o nome condicional (via prop) ou mova a VT nomeada para fora do componente compartilhado, para o consumidor específico.
- `share` tem precedência sobre `enter`/`exit`. Pense em cada caminho de navegação: quando nenhum par correspondente se forma (por exemplo, a página-alvo não tem o mesmo nome), `enter`/`exit` dispara em seu lugar. Considere se o elemento precisa de uma animação de reserva para esses caminhos.
- Nunca use uma saída com fade-out em páginas com morphs compartilhados — use um slide direcional.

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

### Combinando elementos compartilhados com identidade de lista

Elementos compartilhados e identidade de lista são preocupações independentes — não confunda uma com a outra. Quando um item de lista contém um elemento compartilhado (por exemplo, uma imagem que se transforma na visualização de detalhe), use dois limites `<ViewTransition>` aninhados:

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

A VT externa trata a reordenação/animação de entrada da lista. A VT interna trata o morph do elemento compartilhado entre rotas. Faltar qualquer uma das camadas significa que aquela animação simplesmente não acontece.

### Forçando reentrada com `key`

```jsx
<ViewTransition key={searchParams.toString()} enter="slide-up" default="none">
  <ResultsGrid />
</ViewTransition>
```

**Cuidado:** Se estiver envolvendo um `<Suspense>`, mudar a `key` remonta o limite e refaz a busca.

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

Toda VT correspondente ao gatilho dispara simultaneamente em um único `document.startViewTransition`. VTs em transições **diferentes** (navegação vs. resolução posterior de Suspense) não competem.

### Use `default="none"` com generosidade

Sem ele, toda VT dispara o cross-fade do navegador em **toda** transição — resoluções de Suspense, atualizações de `useDeferredValue`, revalidações em segundo plano. Sempre use `default="none"` e habilite explicitamente apenas os gatilhos desejados.

### Dois padrões coexistem

**Padrão A — Slides direcionais:** VT indexada por tipo em cada página, dispara durante a navegação.
**Padrão B — Revelações por Suspense:** Props simples como string, dispara quando os dados carregam (sem tipo).

Elas coexistem porque disparam em momentos diferentes. `default="none"` em ambas evita interferência cruzada. Sempre combine `enter` com `exit`. Coloque VTs direcionais em componentes de página, não em layouts.

### Limitação de VT aninhada

Quando uma VT pai sai, VTs aninhadas dentro dela **não** disparam seu próprio enter/exit — somente a VT mais externa anima. Animações escalonadas por item durante a navegação de página não são possíveis hoje. Veja [react#36135](https://github.com/facebook/react/pull/36135) para uma correção experimental opt-in.

---

## Integração com Next.js

Para a configuração no Next.js (flag `experimental.viewTransition`, prop `transitionTypes` em `next/link`, padrões do App Router, Server Components), veja `references/nextjs.md`.

---

## Acessibilidade

Sempre adicione o CSS de movimento reduzido de `references/css-recipes.md` à sua folha de estilos global.

---

## Arquivos de referência

- **`references/implementation.md`** — Fluxo de implementação passo a passo.
- **`references/patterns.md`** — Padrões, tempo das animações, API de eventos, solução de problemas.
- **`references/css-recipes.md`** — Receitas de animação CSS prontas para uso.
- **`references/nextjs.md`** — Padrões do App Router do Next.js e detalhes de Server Components.

## Documento compilado completo

Para o guia completo com todos os arquivos de referência expandidos: `AGENTS.md`
