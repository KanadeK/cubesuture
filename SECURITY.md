# Security policy

## Supported versions

Security fixes are provided for the latest published minor release.

| Version | Supported |
| --- | --- |
| 0.1.x | Yes |
| Older | No |

## Reporting a vulnerability

Please use GitHub's private security-advisory flow for
[`KanadeK/cubesuture`](https://github.com/KanadeK/cubesuture/security/advisories/new).
Do not open a public issue with an exploit, malicious image, or private asset.

Include the affected version, platform, smallest reproduction, impact, and whether the input must
be user-controlled. You should receive an acknowledgement within seven days. Release timing
depends on severity and a verified fix.

## Security model

CubeSuture is an offline parser and image-processing CLI. It makes no network requests and does
not execute manifest or image content. The main untrusted boundaries are JSON, raster decoders,
filesystem paths, HTML text, and output creation. Input size and format are bounded, external text
is escaped in HTML, absolute paths are not reproduced in reports, and existing output paths are
never overwritten.

The tool still processes complex image formats through Pillow. Only audit assets you are allowed
to read, keep Pillow updated, and run untrusted files with normal OS least privilege.
