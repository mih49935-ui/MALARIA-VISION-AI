# THIRD_PARTY_NOTICES.md

Prepared for release review on 2026-12-15. This inventory is not a license grant to MALARIA VISION AI, its datasets, model weights, checkpoint, or image assets. The project owner has not selected a project license.

## Scope

- Frontend: exact package versions from `frontend/package-lock.json` (198 dependency entries; root package is not counted).
- Backend and AI training: local Python installed-metadata snapshots (80 and 74 distributions). `requirements.txt` uses ranges and is not an exact lockfile. These are snapshots, not fresh-install evidence.
- Machine-readable records: `SBOM.spdx.json` (SPDX 2.3). `NOASSERTION` means metadata did not establish an SPDX license. Exact source distribution license/NOTICE must be checked for every release.
- Retain each dependency's original LICENSE/NOTICE and satisfy copyright, patent, modification, attribution, and file-level copyleft obligations. Microsoft ODBC Driver is under Microsoft terms, not an assumed OSI license.

## Frontend dependencies

| Package | Locked version | Metadata license |
|---|---:|---|
| `@emnapi/core` | `2.0.0-beta.2` | `MIT` |
| `@emnapi/runtime` | `2.0.0-beta.2` | `MIT` |
| `@emnapi/wasi-threads` | `2.2.0` | `MIT` |
| `@napi-rs/wasm-runtime` | `1.2.6` | `MIT` |
| `@oxc-project/types` | `0.156.0` | `MIT` |
| `@oxlint/binding-android-arm-eabi` | `1.93.0` | `MIT` |
| `@oxlint/binding-android-arm64` | `1.93.0` | `MIT` |
| `@oxlint/binding-darwin-arm64` | `1.93.0` | `MIT` |
| `@oxlint/binding-darwin-x64` | `1.93.0` | `MIT` |
| `@oxlint/binding-freebsd-x64` | `1.93.0` | `MIT` |
| `@oxlint/binding-linux-arm-gnueabihf` | `1.93.0` | `MIT` |
| `@oxlint/binding-linux-arm-musleabihf` | `1.93.0` | `MIT` |
| `@oxlint/binding-linux-arm64-gnu` | `1.93.0` | `MIT` |
| `@oxlint/binding-linux-arm64-musl` | `1.93.0` | `MIT` |
| `@oxlint/binding-linux-ppc64-gnu` | `1.93.0` | `MIT` |
| `@oxlint/binding-linux-riscv64-gnu` | `1.93.0` | `MIT` |
| `@oxlint/binding-linux-riscv64-musl` | `1.93.0` | `MIT` |
| `@oxlint/binding-linux-s390x-gnu` | `1.93.0` | `MIT` |
| `@oxlint/binding-linux-x64-gnu` | `1.93.0` | `MIT` |
| `@oxlint/binding-linux-x64-musl` | `1.93.0` | `MIT` |
| `@oxlint/binding-openharmony-arm64` | `1.93.0` | `MIT` |
| `@oxlint/binding-win32-arm64-msvc` | `1.93.0` | `MIT` |
| `@oxlint/binding-win32-ia32-msvc` | `1.93.0` | `MIT` |
| `@oxlint/binding-win32-x64-msvc` | `1.93.0` | `MIT` |
| `@playwright/test` | `1.65.2` | `Apache-2.0` |
| `@reduxjs/toolkit` | `2.16.0` | `MIT` |
| `@rolldown/binding-android-arm-eabi` | `1.2.19` | `MIT` |
| `@rolldown/binding-android-arm64` | `1.2.19` | `MIT` |
| `@rolldown/binding-darwin-arm64` | `1.2.19` | `MIT` |
| `@rolldown/binding-darwin-x64` | `1.2.19` | `MIT` |
| `@rolldown/binding-freebsd-x64` | `1.2.19` | `MIT` |
| `@rolldown/binding-linux-arm-gnueabihf` | `1.2.19` | `MIT` |
| `@rolldown/binding-linux-arm64-gnu` | `1.2.19` | `MIT` |
| `@rolldown/binding-linux-arm64-musl` | `1.2.19` | `MIT` |
| `@rolldown/binding-linux-ppc64-gnu` | `1.2.19` | `MIT` |
| `@rolldown/binding-linux-s390x-gnu` | `1.2.19` | `MIT` |
| `@rolldown/binding-linux-x64-gnu` | `1.2.19` | `MIT` |
| `@rolldown/binding-linux-x64-musl` | `1.2.19` | `MIT` |
| `@rolldown/binding-openharmony-arm64` | `1.2.19` | `MIT` |
| `@rolldown/binding-wasm32-wasi` | `1.2.19` | `MIT` |
| `@rolldown/binding-win32-arm64-msvc` | `1.2.19` | `MIT` |
| `@rolldown/binding-win32-x64-msvc` | `1.2.19` | `MIT` |
| `@rolldown/pluginutils` | `1.1.0` | `MIT` |
| `@standard-schema/spec` | `1.1.0` | `MIT` |
| `@standard-schema/utils` | `0.3.0` | `MIT` |
| `@tybys/wasm-util` | `0.10.4` | `MIT` |
| `@types/d3-array` | `3.2.2` | `MIT` |
| `@types/d3-color` | `3.1.3` | `MIT` |
| `@types/d3-ease` | `3.0.2` | `MIT` |
| `@types/d3-interpolate` | `3.0.4` | `MIT` |
| `@types/d3-path` | `3.1.1` | `MIT` |
| `@types/d3-scale` | `4.0.9` | `MIT` |
| `@types/d3-shape` | `3.2.0` | `MIT` |
| `@types/d3-time` | `3.0.4` | `MIT` |
| `@types/d3-timer` | `3.0.2` | `MIT` |
| `@types/debug` | `4.1.13` | `MIT` |
| `@types/estree` | `1.0.10` | `MIT` |
| `@types/estree-jsx` | `1.0.5` | `MIT` |
| `@types/hast` | `3.0.5` | `MIT` |
| `@types/mdast` | `4.0.4` | `MIT` |
| `@types/ms` | `2.1.0` | `MIT` |
| `@types/react` | `19.3.0` | `MIT` |
| `@types/react-dom` | `19.3.0` | `MIT` |
| `@types/unist` | `3.0.3` | `MIT` |
| `@types/use-sync-external-store` | `0.0.6` | `MIT` |
| `@ungap/structured-clone` | `1.4.0` | `ISC` |
| `@vitejs/plugin-react` | `6.3.0` | `MIT` |
| `bail` | `2.0.2` | `MIT` |
| `ccount` | `2.0.1` | `MIT` |
| `character-entities` | `2.0.2` | `MIT` |
| `character-entities-html4` | `2.1.0` | `MIT` |
| `character-entities-legacy` | `3.0.0` | `MIT` |
| `character-reference-invalid` | `2.0.1` | `MIT` |
| `comma-separated-tokens` | `2.0.3` | `MIT` |
| `csstype` | `3.2.3` | `MIT` |
| `d3-array` | `3.2.5` | `ISC` |
| `d3-color` | `3.1.1` | `ISC` |
| `d3-ease` | `3.0.2` | `BSD-3-Clause` |
| `d3-format` | `3.1.3` | `ISC` |
| `d3-interpolate` | `3.0.2` | `ISC` |
| `d3-path` | `3.1.1` | `ISC` |
| `d3-scale` | `4.0.3` | `ISC` |
| `d3-shape` | `3.2.1` | `ISC` |
| `d3-time` | `3.1.1` | `ISC` |
| `d3-time-format` | `4.1.1` | `ISC` |
| `d3-timer` | `3.0.2` | `ISC` |
| `debug` | `4.4.3` | `MIT` |
| `decimal.js-light` | `2.5.1` | `MIT` |
| `decode-named-character-reference` | `1.3.0` | `MIT` |
| `dequal` | `2.0.3` | `MIT` |
| `detect-libc` | `2.1.2` | `Apache-2.0` |
| `devlop` | `1.1.0` | `MIT` |
| `es-toolkit` | `1.53.2` | `MIT` |
| `estree-util-is-identifier-name` | `3.0.0` | `MIT` |
| `eventemitter3` | `5.0.4` | `MIT` |
| `extend` | `3.0.2` | `MIT` |
| `fdir` | `6.5.0` | `MIT` |
| `fsevents` | `2.3.3` | `MIT` |
| `hast-util-to-jsx-runtime` | `2.3.7` | `MIT` |
| `hast-util-whitespace` | `3.0.0` | `MIT` |
| `html-url-attributes` | `3.0.1` | `MIT` |
| `immer` | `11.2.14` | `MIT` |
| `inline-style-parser` | `0.2.9` | `MIT` |
| `internmap` | `2.0.3` | `ISC` |
| `is-alphabetical` | `2.0.1` | `MIT` |
| `is-alphanumerical` | `2.0.1` | `MIT` |
| `is-decimal` | `2.0.1` | `MIT` |
| `is-hexadecimal` | `2.0.1` | `MIT` |
| `is-plain-obj` | `4.1.0` | `MIT` |
| `lightningcss` | `1.33.0` | `MPL-2.0` |
| `lightningcss-android-arm64` | `1.33.0` | `MPL-2.0` |
| `lightningcss-darwin-arm64` | `1.33.0` | `MPL-2.0` |
| `lightningcss-darwin-x64` | `1.33.0` | `MPL-2.0` |
| `lightningcss-freebsd-x64` | `1.33.0` | `MPL-2.0` |
| `lightningcss-linux-arm-gnueabihf` | `1.33.0` | `MPL-2.0` |
| `lightningcss-linux-arm64-gnu` | `1.33.0` | `MPL-2.0` |
| `lightningcss-linux-arm64-musl` | `1.33.0` | `MPL-2.0` |
| `lightningcss-linux-x64-gnu` | `1.33.0` | `MPL-2.0` |
| `lightningcss-linux-x64-musl` | `1.33.0` | `MPL-2.0` |
| `lightningcss-win32-arm64-msvc` | `1.33.0` | `MPL-2.0` |
| `lightningcss-win32-x64-msvc` | `1.33.0` | `MPL-2.0` |
| `longest-streak` | `3.1.0` | `MIT` |
| `lucide-react` | `1.73.0` | `ISC` |
| `mdast-util-from-markdown` | `2.1.0` | `MIT` |
| `mdast-util-mdx-expression` | `2.0.1` | `MIT` |
| `mdast-util-mdx-jsx` | `3.2.2` | `MIT` |
| `mdast-util-mdxjs-esm` | `2.0.1` | `MIT` |
| `mdast-util-phrasing` | `4.1.0` | `MIT` |
| `mdast-util-to-hast` | `13.2.2` | `MIT` |
| `mdast-util-to-markdown` | `2.2.4` | `MIT` |
| `mdast-util-to-string` | `4.0.0` | `MIT` |
| `micromark` | `4.0.3` | `MIT` |
| `micromark-core-commonmark` | `2.0.4` | `MIT` |
| `micromark-factory-destination` | `2.0.1` | `MIT` |
| `micromark-factory-label` | `2.0.1` | `MIT` |
| `micromark-factory-space` | `2.1.0` | `MIT` |
| `micromark-factory-title` | `2.0.1` | `MIT` |
| `micromark-factory-whitespace` | `2.0.1` | `MIT` |
| `micromark-util-character` | `2.1.1` | `MIT` |
| `micromark-util-chunked` | `2.0.1` | `MIT` |
| `micromark-util-classify-character` | `2.0.1` | `MIT` |
| `micromark-util-combine-extensions` | `2.0.1` | `MIT` |
| `micromark-util-decode-numeric-character-reference` | `2.0.2` | `MIT` |
| `micromark-util-decode-string` | `2.0.1` | `MIT` |
| `micromark-util-edit-map` | `1.0.0` | `MIT` |
| `micromark-util-encode` | `2.0.1` | `MIT` |
| `micromark-util-html-tag-name` | `2.0.1` | `MIT` |
| `micromark-util-normalize-identifier` | `2.0.1` | `MIT` |
| `micromark-util-resolve-all` | `2.0.1` | `MIT` |
| `micromark-util-sanitize-uri` | `2.0.1` | `MIT` |
| `micromark-util-subtokenize` | `2.1.0` | `MIT` |
| `micromark-util-symbol` | `2.0.1` | `MIT` |
| `micromark-util-types` | `2.0.3` | `MIT` |
| `ms` | `2.1.3` | `MIT` |
| `nanoid` | `3.3.20` | `MIT` |
| `oxlint` | `1.93.0` | `MIT` |
| `parse-entities` | `4.0.2` | `MIT` |
| `@types/unist` | `2.0.11` | `MIT` |
| `picocolors` | `1.1.1` | `ISC` |
| `picomatch` | `4.0.7` | `MIT` |
| `playwright` | `1.65.2` | `Apache-2.0` |
| `playwright-core` | `1.65.2` | `Apache-2.0` |
| `postcss` | `8.5.32` | `MIT` |
| `property-information` | `7.2.0` | `MIT` |
| `react` | `19.3.1` | `MIT` |
| `react-dom` | `19.3.1` | `MIT` |
| `react-is` | `19.3.1` | `MIT` |
| `react-markdown` | `10.1.0` | `MIT` |
| `react-redux` | `9.3.1` | `MIT` |
| `recharts` | `3.11.3` | `MIT` |
| `redux` | `5.0.1` | `MIT` |
| `redux-thunk` | `3.1.0` | `MIT` |
| `remark-parse` | `11.0.0` | `MIT` |
| `remark-rehype` | `11.1.2` | `MIT` |
| `reselect` | `5.2.0` | `MIT` |
| `rolldown` | `1.2.19` | `MIT` |
| `scheduler` | `0.28.0` | `MIT` |
| `source-map-js` | `1.2.2` | `BSD-3-Clause` |
| `space-separated-tokens` | `2.0.2` | `MIT` |
| `stringify-entities` | `4.0.5` | `MIT` |
| `style-to-object` | `2.0.2` | `MIT` |
| `tiny-invariant` | `1.3.3` | `MIT` |
| `tinyglobby` | `0.2.17` | `MIT` |
| `trim-lines` | `3.0.1` | `MIT` |
| `trough` | `2.2.0` | `MIT` |
| `tslib` | `2.9.1` | `0BSD` |
| `unified` | `11.0.5` | `MIT` |
| `unist-util-is` | `6.0.1` | `MIT` |
| `unist-util-position` | `5.0.0` | `MIT` |
| `unist-util-stringify-position` | `4.0.0` | `MIT` |
| `unist-util-visit` | `5.2.0` | `MIT` |
| `unist-util-visit-parents` | `6.1.0` | `MIT` |
| `use-sync-external-store` | `1.7.0` | `MIT` |
| `vfile` | `6.0.3` | `MIT` |
| `vfile-message` | `4.0.4` | `MIT` |
| `victory-vendor` | `38.1.1` | `MIT AND ISC AND BSD-3-Clause` (exact `package-lock.json` and installed package metadata) |
| `vite` | `8.3.8` | `MIT` |
| `zwitch` | `2.0.4` | `MIT` |

## Python installed metadata snapshots

| Environment | Package | Observed version | Metadata license |
|---|---|---:|---|
| AI training | `absl-py` | `2.5.1` | `Apache-2.0` |
| AI training | `annotated-doc` | `0.0.6` | `MIT` |
| AI training | `annotated-types` | `0.8.0` | `MIT` |
| AI training | `anyio` | `4.16.0` | `MIT` |
| AI training | `argon2-cffi` | `25.1.0` | `MIT` |
| AI training | `argon2-cffi-bindings` | `26.2.0` | `MIT` |
| AI training | `astunparse` | `1.6.3` | `NOASSERTION` |
| AI training | `certifi` | `2026.11.20` | `MPL-2.0` |
| AI training | `cffi` | `2.1.1` | `NOASSERTION` |
| AI training | `charset-normalizer` | `3.5.2` | `MIT` |
| AI training | `click` | `8.5.1` | `BSD-3-Clause` |
| AI training | `cryptography` | `50.0.2` | `NOASSERTION` |
| AI training | `distro` | `1.9.0` | `NOASSERTION` |
| AI training | `dnspython` | `2.9.2` | `ISC` |
| AI training | `email-validator` | `2.4.0` | `NOASSERTION` |
| AI training | `et_xmlfile` | `2.0.0` | `MIT` |
| AI training | `fastapi` | `0.162.7` | `MIT` |
| AI training | `flatbuffers` | `25.12.19` | `NOASSERTION` |
| AI training | `gast` | `0.7.0` | `NOASSERTION` |
| AI training | `google-auth` | `2.63.1` | `NOASSERTION` |
| AI training | `google-genai` | `1.75.0` | `Apache-2.0` |
| AI training | `google-pasta` | `0.2.0` | `NOASSERTION` |
| AI training | `grpcio` | `1.85.3` | `Apache-2.0` |
| AI training | `h11` | `0.16.0` | `MIT` |
| AI training | `h5py` | `3.16.0` | `BSD-3-Clause` |
| AI training | `httpcore` | `1.0.9` | `BSD-3-Clause` |
| AI training | `httptools` | `0.9.0` | `MIT` |
| AI training | `httpx` | `0.28.1` | `BSD-3-Clause` |
| AI training | `idna` | `3.20` | `BSD-3-Clause` |
| AI training | `keras` | `3.15.1` | `NOASSERTION` |
| AI training | `libclang` | `18.1.1` | `NOASSERTION` |
| AI training | `Markdown` | `3.11.3` | `BSD-3-Clause` |
| AI training | `markdown-it-py` | `4.3.0` | `MIT` |
| AI training | `MarkupSafe` | `3.0.4` | `BSD-3-Clause` |
| AI training | `mdurl` | `0.1.2` | `MIT` |
| AI training | `ml_dtypes` | `0.7.0` | `Apache-2.0` |
| AI training | `namex` | `0.1.0` | `NOASSERTION` |
| AI training | `numpy` | `2.2.6` | `NOASSERTION` |
| AI training | `openpyxl` | `3.1.5` | `MIT` |
| AI training | `opentelemetry-api` | `1.45.2` | `Apache-2.0` |
| AI training | `opt_einsum` | `3.4.0` | `MIT` |
| AI training | `optree` | `0.20.0` | `Apache-2.0` |
| AI training | `packaging` | `26.3` | `NOASSERTION` |
| AI training | `pillow` | `13.0.0` | `MIT-CMU` (installed distribution LICENSE) |
| AI training | `pip` | `26.3` | `MIT` |
| AI training | `protobuf` | `7.36.2` | `NOASSERTION` |
| AI training | `pwdlib` | `0.4.2` | `MIT` |
| AI training | `pyasn1` | `0.6.5` | `BSD-2-Clause` |
| AI training | `pyasn1_modules` | `0.4.2` | `NOASSERTION` |
| AI training | `pycparser` | `3.12` | `BSD-3-Clause` |
| AI training | `pydantic` | `2.14.3` | `MIT` |
| AI training | `pydantic_core` | `2.50.4` | `MIT` |
| AI training | `Pygments` | `2.21.0` | `BSD-2-Clause` |
| AI training | `PyJWT` | `2.15.1` | `MIT` |
| AI training | `pymongo` | `4.20.0` | `Apache-2.0` |
| AI training | `pyodbc` | `5.5.0` | `NOASSERTION` |
| AI training | `python-dotenv` | `1.2.4` | `BSD-3-Clause` |
| AI training | `python-multipart` | `0.0.34` | `Apache-2.0` |
| AI training | `PyYAML` | `6.0.3` | `MIT` |
| AI training | `reportlab` | `5.1.3` | `BSD-3-Clause` (installed distribution LICENSE) |
| AI training | `requests` | `2.34.2` | `Apache-2.0` |
| AI training | `rich` | `15.0.0` | `MIT` |
| AI training | `setuptools` | `84.2.1` | `MIT` |
| AI training | `six` | `1.17.0` | `MIT` |
| AI training | `sniffio` | `1.3.1` | `MIT OR Apache-2.0` |
| AI training | `starlette` | `1.10.0` | `BSD-3-Clause` |
| AI training | `tenacity` | `9.1.4` | `NOASSERTION` |
| AI training | `tensorboard` | `2.20.0` | `NOASSERTION` |
| AI training | `tensorboard-data-server` | `0.7.2` | `NOASSERTION` |
| AI training | `tensorflow` | `2.20.0` | `NOASSERTION` |
| AI training | `termcolor` | `3.3.0` | `MIT` |
| AI training | `typing_extensions` | `4.16.0` | `NOASSERTION` |
| AI training | `typing-inspection` | `0.4.5` | `MIT` |
| AI training | `urllib3` | `2.8.0` | `MIT` |
| AI training | `uvicorn` | `0.54.0` | `BSD-3-Clause` |
| AI training | `watchfiles` | `1.3.0` | `MIT` |
| AI training | `websockets` | `16.1.1` | `BSD-3-Clause` |
| AI training | `Werkzeug` | `3.1.9` | `BSD-3-Clause` |
| AI training | `wheel` | `0.48.0` | `MIT` |
| AI training | `wrapt` | `2.5.2` | `BSD-2-Clause` |
| AI training | `absl-py` | `2.5.1` | `Apache-2.0` |
| AI training | `astunparse` | `1.6.3` | `NOASSERTION` |
| AI training | `attrs` | `26.1.0` | `MIT` |
| AI training | `certifi` | `2026.10.23` | `MPL-2.0` |
| AI training | `charset-normalizer` | `3.5.2` | `MIT` |
| AI training | `cloudpickle` | `3.1.3` | `BSD-3-Clause` |
| AI training | `colorama` | `0.4.6` | `BSD-3-Clause` |
| AI training | `contourpy` | `1.3.3` | `NOASSERTION` |
| AI training | `cycler` | `0.12.1` | `NOASSERTION` |
| AI training | `dm-tree` | `0.1.10` | `NOASSERTION` |
| AI training | `docstring_parser` | `0.18.0` | `MIT` |
| AI training | `einops` | `0.8.2` | `MIT` |
| AI training | `etils` | `1.15.0` | `Apache-2.0` |
| AI training | `flatbuffers` | `25.12.19` | `NOASSERTION` |
| AI training | `fonttools` | `4.68.0` | `MIT` |
| AI training | `fsspec` | `2026.9.0` | `BSD-3-Clause` |
| AI training | `gast` | `0.7.0` | `NOASSERTION` |
| AI training | `google-pasta` | `0.2.0` | `NOASSERTION` |
| AI training | `googleapis-common-protos` | `1.76.0` | `Apache-2.0` |
| AI training | `grpcio` | `1.85.3` | `Apache-2.0` |
| AI training | `h5py` | `3.16.0` | `BSD-3-Clause` |
| AI training | `idna` | `3.20` | `BSD-3-Clause` |
| AI training | `immutabledict` | `4.3.1` | `MIT` |
| AI training | `importlib_resources` | `7.1.0` | `Apache-2.0` |
| AI training | `joblib` | `1.6.0` | `BSD-3-Clause` |
| AI training | `keras` | `3.15.1` | `NOASSERTION` |
| AI training | `kiwisolver` | `1.5.1` | `NOASSERTION` |
| AI training | `libclang` | `18.1.1` | `NOASSERTION` |
| AI training | `Markdown` | `3.11.3` | `BSD-3-Clause` |
| AI training | `markdown-it-py` | `4.3.0` | `MIT` |
| AI training | `MarkupSafe` | `3.0.4` | `BSD-3-Clause` |
| AI training | `matplotlib` | `3.11.2` | `NOASSERTION` |
| AI training | `mdurl` | `0.1.2` | `MIT` |
| AI training | `ml_dtypes` | `0.7.0` | `Apache-2.0` |
| AI training | `namex` | `0.1.0` | `NOASSERTION` |
| AI training | `narwhals` | `2.29.0` | `MIT` |
| AI training | `numpy` | `2.2.6` | `NOASSERTION` |
| AI training | `opt_einsum` | `3.4.0` | `MIT` |
| AI training | `optree` | `0.20.0` | `Apache-2.0` |
| AI training | `packaging` | `26.3` | `NOASSERTION` |
| AI training | `pandas` | `3.1.1` | `BSD-3-Clause` |
| AI training | `pillow` | `13.0.0` | `MIT-CMU` (installed distribution LICENSE) |
| AI training | `pip` | `26.3` | `MIT` |
| AI training | `promise` | `2.3` | `MIT` |
| AI training | `protobuf` | `7.36.2` | `NOASSERTION` |
| AI training | `psutil` | `7.2.2` | `BSD-3-Clause` |
| AI training | `pyarrow` | `26.0.1` | `Apache-2.0` |
| AI training | `Pygments` | `2.21.0` | `BSD-2-Clause` |
| AI training | `pyparsing` | `3.3.3` | `MIT` |
| AI training | `python-dateutil` | `4.0.0` | `BSD-3-Clause` |
| AI training | `requests` | `2.34.2` | `Apache-2.0` |
| AI training | `rich` | `15.0.0` | `MIT` |
| AI training | `scikit-learn` | `1.9.1` | `BSD-3-Clause` |
| AI training | `scipy` | `1.17.1` | `NOASSERTION` |
| AI training | `seaborn` | `0.13.2` | `BSD-3-Clause` |
| AI training | `setuptools` | `84.2.1` | `MIT` |
| AI training | `simple-parsing` | `0.1.9` | `NOASSERTION` |
| AI training | `six` | `1.17.0` | `MIT` |
| AI training | `tensorboard` | `2.20.0` | `NOASSERTION` |
| AI training | `tensorboard-data-server` | `0.7.2` | `NOASSERTION` |
| AI training | `tensorflow` | `2.20.0` | `NOASSERTION` |
| AI training | `tensorflow-datasets` | `4.9.10` | `NOASSERTION` |
| AI training | `tensorflow-metadata` | `1.21.0` | `NOASSERTION` |
| AI training | `termcolor` | `3.3.0` | `MIT` |
| AI training | `threadpoolctl` | `3.8.0` | `BSD-3-Clause` |
| AI training | `toml` | `0.10.2` | `MIT` |
| AI training | `tqdm` | `4.70.1` | `NOASSERTION` |
| AI training | `typing_extensions` | `4.16.0` | `NOASSERTION` |
| AI training | `tzdata` | `2026.6` | `Apache-2.0` |
| AI training | `urllib3` | `2.8.0` | `MIT` |
| AI training | `Werkzeug` | `3.1.9` | `BSD-3-Clause` |
| AI training | `wheel` | `0.48.0` | `MIT` |
| AI training | `wrapt` | `2.5.2` | `BSD-2-Clause` |
| AI training | `zipp` | `4.1.2` | `MIT` |

## Notice completion required before a binary/source bundle

This generated inventory intentionally does not invent copyright holders or reproduce license text based only on incomplete metadata. For the exact approved release, retain original license and NOTICE files from each dependency distribution and add the required notices to the package. Add any required Apache NOTICE, MPL-covered file, attribution, and Microsoft ODBC notices. The project owner must choose the project license separately; this document does not make that choice.

### License metadata follow-up - 2026-12-16

Three package names with prior `NOASSERTION` declared-license metadata were resolved from available exact-version evidence: `victory-vendor` 38.1.1 (`MIT AND ISC AND BSD-3-Clause`, package-lock plus matching installed package metadata), Pillow 13.0.0 (`MIT-CMU`, matching installed distribution LICENSE), and ReportLab 5.1.3 (`BSD-3-Clause`, matching installed distribution LICENSE). The corresponding SPDX package records were updated; `licenseConcluded` was set only for these records because the identified versioned license metadata/files support it.

The refreshed SBOM retains `NOASSERTION` for **46 dependency records across 32 distinct package names** where the available lock/snapshot metadata did not establish the license. Python entries are installed-environment snapshots, not a version lock matching `requirements.txt`; do not treat this SBOM as a complete release audit. The project root remains `NOASSERTION`; no project license was selected or granted. Keep public release blocked until remaining package licenses and exact release notices are checked.

## Website visual asset review - 2026-12-16

The project owner confirms that the website imagery was created during MALARIA VISION AI work with ChatGPT/Codex and was not deliberately downloaded from an external image source. This is owner-provided provenance; it does not identify the exact tool or method for each file. File inspection and frontend references show:

| File | Classification from available evidence | Used by website | Handover note |
|---|---|---|---|
| `frontend/src/assets/hero.png` | Raster abstract illustration. Owner confirms project creation with ChatGPT/Codex; file bytes cannot distinguish generated pixels from a coded/exported design. | No reference found in frontend source/CSS/index. | Exclude from the source handover package because unused; retain in the workspace/history. Owner provenance is recorded, without calling it definitively AI-generated. |
| `frontend/public/favicon.svg` | Newly replaced with a project-authored SVG blood-cell mark using basic SVG shapes and gradients; no external image or logo path. | Yes: `frontend/index.html` links `/favicon.svg`. | Include in the Private academic source package. |
| `frontend/public/icons.svg` | SVG symbol sprite with Bluesky, Discord, GitHub, X and custom documentation/profile symbols. It is hand-authored SVG markup in form, but authorship/source of the paths is unverified. | No reference found in frontend source/CSS/index. | Exclude from commit pending path provenance/rights review. |
| `frontend/src/assets/react.svg` | React atom logo; recognizable framework/vendor branding and consistent with a React starter asset. | No reference found in frontend source/CSS/index. | Exclude from commit as unused starter/vendor asset; no need to ship it for current app references. |
| `frontend/src/assets/vite.svg` | Vite bolt logo; recognizable framework/vendor branding and consistent with a Vite starter asset. | No reference found in frontend source/CSS/index. | Exclude from commit as unused starter/vendor asset; no need to ship it for current app references. |

All five files first appear in the existing initial GitHub commit. The owner statement supports the hero's private academic handover provenance, but does not establish authorship of the other four files. OpenAI's Terms of Use state that, as between the user and OpenAI and to the extent permitted by law, the user owns Output; that statement does not establish that each asset is ChatGPT output, does not determine Codex-specific terms, and does not resolve third-party rights in recognizable logos. Do not infer a blanket project license from it. See [OpenAI Terms of Use](https://openai.com/policies/terms-of-use/).
