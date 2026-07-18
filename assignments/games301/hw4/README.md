# HW4 — Boundary First Flattening

## Algorithm

The symmetric cotangent Laplacian supplies the Neumann-to-Dirichlet Yamabe
solve. Vertex scale factors change each boundary edge by the exponential mean
endpoint scale. Target exterior angles define unit edge tangents. The actual
boundary lengths then come from the positive weighted BFF closure objective
`1/2 sum (l_tilde-l_star)^2/l_original`, subject to its two vector constraints.

For the circle target, the unit-disk fixed point from BFF Section 6.5 makes the
length/curvature data compatible; the real coordinate is extended harmonically
and the imaginary coordinate comes from the Hilbert/Neumann conjugate solve in
Algorithm 6. As the paper explains, this holomorphic lane need not interpolate
both target boundary coordinates exactly. For rectangle corners, BFF Section
6.3 deliberately uses two-coordinate harmonic interpolation so all four sharp
sides are reproduced exactly.

## Run

Run the common pytest gate and official `cathead.obj` runner from the top-level
README. The Eigen C++ target is only a supplemental formula smoke; the preserved
Qt/OpenGL viewer remains the original lane.

## Verification

Checks cover Laplacian symmetry/PSD/zero row sums, the original-length-weighted
closure KKT solution, actual invocation and integration of its closed lengths,
Hilbert Neumann residual, strict injectivity, constant-radius circle geometry,
exact rectangle sides, official-mesh execution, and deterministic visuals.

## Limitations

The portable reference targets a single disk boundary. Closed surfaces,
multiple holes, and meshes with degenerate triangles require preprocessing.
