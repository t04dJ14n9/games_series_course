# HW1 — explicit versus backward Euler

This artifact advances one mass attached to a spring with both forward and backward
Euler. The state and initial condition are identical, so the comparison isolates the
integrator. `main.py` exposes a deterministic stiff case; the result generator creates
the visual comparison. Its source is the official course-page prompt preserved in
`raw/games-courses/games201-official-course-materials.md`: implement any implicit
integrator and compare it with an explicit integrator. Lecture 7's `code.zip` is MPM
example code and is intentionally not cited as this assignment's prompt.

## Derivation

For `m x¨ = -k x`, write `x˙=v` and `v˙=-(k/m)x`. Forward Euler is
`xₙ₊₁=xₙ+h vₙ`, `vₙ₊₁=vₙ-h(k/m)xₙ`. Its amplification eigenvalues have magnitude
`sqrt(1+h²k/m)>1`, so an undamped oscillator gains numerical energy.

Backward Euler evaluates the derivative at the new state:

```text
[ 1       -h ] [xₙ₊₁] = [xₙ]
[ h k/m    1 ] [vₙ₊₁]   [vₙ]
```

Elimination gives `xₙ₊₁=(xₙ+h vₙ)/(1+h²k/m)` and
`vₙ₊₁=vₙ-h(k/m)xₙ₊₁`. It remains stable for a stiff spring but adds numerical damping;
stability is not the same as physical accuracy.

## Integration into a game-engine loop

A physics subsystem owns `(x,v)` and advances it at a fixed tick. The server should log
integrator name, parameters, tick, and energy so a replay can explain divergence. In a
larger engine the 2×2 solve becomes a sparse system; assembling constraints resembles
building a dependency graph, while solving it is the transaction commit. Rendering reads
an interpolated snapshot and never performs a hidden extra step.

For a backend developer, `dt` belongs in protocol/config versioning: changing it alters
the meaning of every replay and prediction, much like changing event-schema semantics.

## Verification

The acceptance test demonstrates forward-Euler energy explosion at a deliberately large
step and bounded, decaying backward-Euler energy. At a small step both must agree with the
analytic cosine/sine solution. Arrays include the initial boundary, making tick counts and
observability unambiguous.

## Failure modes

- Updating velocity first and then position silently implements symplectic Euler, not the
  forward-Euler method being compared.
- Solving with the old position is not backward Euler.
- Large stable steps can be visibly over-damped even though they do not explode.
- Variable-step clients cannot reproduce a fixed-step authoritative server.
- Logging only final position hides when energy first diverged.
