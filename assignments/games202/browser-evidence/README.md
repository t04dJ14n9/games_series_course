# GAMES202 original WebGL evidence

These 1280×720 captures were taken on 2026-07-15 in the Codex in-app browser
on an Apple M3 Pro. Each page was served from `127.0.0.1`, allowed to finish
loading its official assets, and inspected with an empty browser error/warning
log. The images are evidence of the original WebGL lane; the CPU tests remain
the independent numerical acceptance oracle.

| Assignment | Observed frame | SHA-256 |
| --- | --- | --- |
| HW0 | Textured Mary mesh with moving point-light Blinn–Phong shading | `fc54ad58ccee5b3c9b8e81a13b1a7632551c8c5b39e50a2bce6326544a18fca3` |
| HW1 | Two textured casters, receiver plane, and PCSS shadows | `5611f28e94d79f3643506b8fc25dcd88eec5248d6878cf41c11f16f7cb8f5fda` |
| HW2 | Face-expanded bunny PRT under the Grace Cathedral cubemap | `046c0eb23c561c6e9d4c8364d607b1689decb9d2de1ac5be4b5a8b80493023fe` |
| HW3 | G-buffer scene with direct light, shadowing, and the SSR/GI pass | `087ce7bbf485f4597a97d518a9fa8f9a3c0a8f672dba527749283701d6953c43` |
| HW4 | Cornell-box comparison grid for GGX and Kulla–Conty | `d2f97e0b9741679b6a17982b70ed28e17041d4965c1b409b75a0df17d5ad3343` |

Run `../verify_browser_evidence.sh hwN` to validate a capture and every GLSL
file used by that homework. Recaptures can differ because HW0 animates its
light and GPU rasterization is not defined byte-for-byte across drivers.
