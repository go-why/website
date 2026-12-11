---
title: "Document"
weight: 111
---

A `.oo` document is a possibility. SemCards, the prototype, may use it. The card has a name, a prototype, slots, methods. It is not Why: `arena` is not a word of `.oo`.

> A `.oo` file is a sequence of objects. The indentation is the block. `//` comments to the end of the line. The image loaded at boot is the copy. The file remains the truth. The program does not create an object, does not free one, and does not inspect itself.

```
object Stack : Part
  qty: 0
  value: 0
  on take (q):
    me.moved = 0
    if me.qty > 0:
      me.moved = me.value * q / me.qty
    me.value = me.value - me.moved
    me.qty = me.qty - q

object MillIn : Stack
  qty: 2000000
  value: 16320
```

> An object has a name, an optional prototype, slots and methods. `object MillIn : Stack` reads `qty` on `Stack` until `MillIn` writes it. The write always falls on the receiver.

> A method is `on name (params):`. There is no function, no `return`. The value of the method is the last value computed.

> The values are `nothing`, `true`, `false`, the integer, the text, the list, the object, the canvas.

> The list is the only aggregate. `[a, b]`. `add`, `remove`, `length`, `at`. `for x in liste:` copies the list before walking.

> The canvas is not built by the program. The host passes it to `draw`. The methods (`rect`, `text`, `frame`, `hit`, `chrome`, `card`) record orders the host replays. They return `nothing`.

> An error is a host fault: `slot absent`, `object absent`, `method absent`, `wrong number of arguments`, `element absent`, `out of list`, `division by zero`, `call deeper than 48`, `if expects a boolean`, `different kinds`, `write target`. The program does not catch it.

**Diagnostic.** `slot absent` — reading a slot the document does not have. `object absent` — calling on an object without that name. `method absent` — calling a method the document does not have. `wrong number of arguments` — the call, or the primitive, does not have the number of arguments expected. `element absent` — `remove` on an element the list does not have. `out of list` — `at` outside the bounds of the list. `division by zero` — dividing by zero. `call deeper than 48` — the calls go too deep. `if expects a boolean` — the condition of an `if` is not a boolean. `different kinds` — an operator or a comparison carries two different kinds. `write target` — the left of an assignment is neither a name, nor a path starting from a name.

**Not in this version.** The pointer, the allocation, the concurrency, the class, the generic in a document.
