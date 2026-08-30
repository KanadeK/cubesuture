# Project research: why CubeSuture exists

Research date: 2026-08-30

## Question

Is there a useful open-source gap around cubemaps that is not another converter, viewer,
filter, or empty interface?

The target gap was defined narrowly: start with six separate, same-size face images whose
order and in-plane rotation are not trusted; infer one self-consistent cube; quantify why the
answer wins; and export evidence plus corrected copies without changing pixels at the seams.

## Method

Representative GitHub and web searches included:

- `cubemap face order rotation automatic seam solver`
- `cubemap seam validator face orientation`
- `cubemap face rearrange rotate repair CLI`
- `cubemap generator face orientation seam validation open source`

Results were then checked against the projects' own documentation. This is a dated,
representative search, not a proof that no similar repository exists anywhere on GitHub.

## Representative projects

| Project | Documented center of gravity | Difference from CubeSuture |
| --- | --- | --- |
| [cmft](https://github.com/dariomanesku/cmft) | CLI filtering and conversion among cubemap layouts and formats | Accepts declared layout types; does not document global recovery of six unknown face identities and rotations with runner-up evidence |
| [cmftStudio](https://github.com/dariomanesku/cmftStudio) | GUI counterpart for cmft, previewing and filtering known environment-map layouts | Interactive environment-map workflow rather than a deterministic unknown-face recovery report |
| [AMD CubeMapGen](https://gpuopen.com/archived/cubemapgen/) | Filtering, mipmaps, seam fixup, and interactive assembly with manual flips | Its documented assembly is interactive; CubeSuture searches placements/transforms and leaves original seam pixels unchanged |
| [ComfyUI-DreamCube](https://github.com/cedarconnor/ComfyUI-DreamCube) | Projection/depth workflow, named cubemap faces, boundary consistency, and seam validation | Validates a cubemap already represented by semantic faces; it does not document assignment search over six unknown files |
| [kubi](https://github.com/indus/kubi) | Fast equirectangular-to-cubemap conversion and output layouts | Projection conversion, not forensic recovery of a scrambled face set |
| [OpenGL cubemap orientation](https://wikis.khronos.org/opengl/Cubemap_Texture) | Reference material for face selection, orientation, and seam behavior | Establishes the orientation problem; it is documentation, not a recovery tool |

At the research date, these representative results did not surface a project combining all
of CubeSuture's core path:

1. six unknown separate face files;
2. global face-position and rotation search, with optional mirroring;
3. best-versus-runner-up confidence evidence;
4. all 12 oriented seam scores and stable finding codes;
5. deterministic JSON, script-free HTML, and create-only corrected PNG copies.

## Product decision

Build a small offline CLI around that complete path. Do not compete with established tools on
panorama conversion, HDR/IBL filtering, mipmaps, rendering, or seam blending. CubeSuture can
sit before those tools: it decides whether a pile of six files is internally defensible and
produces a canonical handoff.

The adoption hypothesis is that a focused, inspectable command solves a recurring asset-pipeline
failure that otherwise requires trial-and-error imports. Useful examples, deterministic CI, and
plain evidence make the repository shareable. No research can guarantee stars or traffic, and
the project does not claim that.

## Re-evaluation trigger

Re-run this comparison before adding a large new feature or if a direct equivalent is reported.
Prefer interoperability or a sharper scope over duplicating a mature project.
