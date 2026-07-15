# Vendored GLM dependency

This directory contains the header-only GLM **0.9.9.8** source required by the
recovered GAMES106 Vulkan framework. It was copied from upstream commit
`bf71a834948186f4097caa076cd2663c69a10e1e` so a clean course checkout does not
depend on a nested Git repository or reviewer-local include path.

Upstream: <https://github.com/g-truc/glm>

The upstream license is retained as `copying.txt`. Only the `glm/` header tree
is vendored; upstream tests, documentation builds, and repository metadata are
not needed by the coursework.
