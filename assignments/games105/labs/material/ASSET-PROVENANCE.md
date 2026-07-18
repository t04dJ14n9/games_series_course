# Skinning model provenance

The original Panda3D lane expects `test.bam` in this directory.
The file is intentionally ignored by `assignments/games105/.gitignore` because
it exceeds GitHub's normal per-file limit; this record is the publishable
reacquisition contract.

- Official public source: <https://disk.pku.edu.cn/link/AAF8EDBD6542AE4C02BD8A0909FE03FC5D>
- Size: `155475267` bytes
- SHA-256: `6a4ff2cb6c7e447076a24496c9b25d64f1f21ff61280e488d8fa10bb63f052a6`
- Recorded acquisition: `raw/games-courses/2026-07-15-games-assignment-source-recovery.md`

The upstream fallback `test.gltf` is `33,833,251` bytes with SHA-256
`330390a226774447fd985d43cd11b69663216deebb4638156d395266df58a3d8`.

`test.bam` exceeds GitHub's normal 100 MiB per-file limit. If the publishing
allowlist omits large course binaries, download it from the official source,
verify the hash above, and place it at `assignments/games105/labs/material/test.bam`
before running the original skinning smoke. Git LFS is an alternative when the
target repository has LFS storage configured.
