# GAMES203 PDF Validation Recovery

> Source: Local PDF validation against GAMES203 assigned-reading links and lawful academic mirrors
> Collected: 2026-07-13
> Published: Unknown

Four GAMES203 URLs used a `.pdf` filename but returned HTML/error documents when downloaded. The original HTTP response bodies remain preserved at their first-pass paths. Valid copies of the assigned papers were collected from academic or author-hosted mirrors:

- Bernardini and Rushmeier, “The 3D Model Acquisition Pipeline”: [CUNY course mirror](assets/games203/recovered-validation/3D-Model-Acquisition-Pipeline.pdf) — [source URL](https://www.cs.hunter.cuny.edu/~ioannis/3DP_S09/pipeline.fausto.pdf)
- Hoppe et al., “Surface Reconstruction from Unorganized Points”: [Carnegie Mellon course mirror](assets/games203/recovered-validation/Surface-Reconstruction-Unorganized-Points.pdf) — [source URL](https://www.cs.cmu.edu/~seitz/course/SIGG99/papers/hoppe92.pdf)
- Pauly et al., “Shape Modeling with Point-Sampled Geometry”: [Stanford course mirror](assets/games203/recovered-validation/Shape-Modeling-Point-Sampled-Geometry.pdf) — [source URL](https://graphics.stanford.edu/courses/cs468-03-fall/Papers/Pauly_ShapeModeling.pdf)
- Singer, “Angular Synchronization by Eigenvectors and Semidefinite Programming”: [arXiv author manuscript](assets/games203/recovered-validation/Angular-Synchronization.pdf) — [source URL](https://arxiv.org/pdf/0905.3174)

All four replacement files pass `pdfinfo` validation.
