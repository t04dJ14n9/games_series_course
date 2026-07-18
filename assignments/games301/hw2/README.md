# HW2 — flip-free symmetric Dirichlet optimization

## Algorithm

Each 3D triangle is expressed in a local orthonormal 2D frame. For its affine
Jacobian `J`, the area-weighted energy is `||J||_F^2 + ||J^-1||_F^2`; its exact
matrix gradient is `2 (J - J^-T J^-1 J^-T)`. The analytic 4-by-4 element
Hessian is diagonalized and its non-positive eigenmodes are clamped before
global assembly. With boundary UVs fixed, the solver computes the projected
Newton direction and accepts only flip-free Armijo-decreasing steps.

## Run

Use the shared pytest command in HW1 or the official-mesh runner in the
top-level README. The narrow C++ Eigen smoke evaluates the same element energy
and analytic Jacobian gradient, but not the full optimizer.

## Verification

Finite differences check four independent gradient coordinates. Semantic tests
also require a symmetric PSD-projected Hessian and a Newton direction that is
not merely a scaled negative gradient. The optimizer must produce a monotone
history, reduce energy by at least twenty percent, and retain positive areas.

## Limitations

The line search is deliberately conservative near singular triangles. A badly
flipped initial map must first be replaced by an injective Tutte initialization.
