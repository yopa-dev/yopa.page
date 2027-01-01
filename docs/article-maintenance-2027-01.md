# Article Maintenance: 2027-01

Reviewed: 2027-01-01

This ledger records the January 2027 freshness fixes and follows the conventions of the [2026-10 freshness pass](article-maintenance-2026-10.md).

## Creating Zip Files from JSON Configuration with Node.js and TypeScript

- Article: [2023-06-28-Creating-Zip-Files-from-JSON-Configuration-with-NodeJS-and-TypeScript.md](../content/blog/2023-06-28-Creating-Zip-Files-from-JSON-Configuration-with-NodeJS-and-TypeScript.md)
- URL preserved: `/blog/2023-06-28-creating-zip-files-from-json-configuration-with-nodejs-and-typescript.html`
- Original publication date preserved: `2023-07-03T01:25:00-04:00`. Updated `lastmod` and `reviewed_at` to `2027-01-01`.

### Finding

High severity. The post imported archiver with `import * as archiver from 'archiver';` and called that module namespace as `archiver('zip', ...)` in both the complete script and the explanatory block. A namespace import is an object, not a callable function. With archiver 8.0.0, the latest release on npm as of 2027-01-01, running the original script failed with `TypeError: archiver is not a function`.

### Source

[archiver README](https://github.com/archiverjs/node-archiver/blob/52d1d349dfa2bf17956ecab56f477736688a9c5e/README.md), checked on 2027-01-01. It is identical to the README shipped in the archiver 8.0.0 npm package. The README quotes:

> import { ZipArchive } from "archiver";

and

> const archive = new ZipArchive(

with the same compression option, `zlib: { level: 9 }`. The npm registry listed no later stable release after 8.0.0. The earlier audit also found that the namespace call failed with archiver 7.0.1; archiver 7 was not rerun for this change.

### Fix

The import is now `import { ZipArchive } from 'archiver';`, and both calls are now `const archive = new ZipArchive({` followed by the unchanged `zlib: { level: 9 }` option. The path validation and the rest of the script are unchanged.

### Local reproduction

Both versions were extracted directly from the article into separate directories under a temporary npm project. The project used Node.js 24.24.0, archiver 8.0.0, @types/archiver 8.0.0, @types/node 26.6.12, and TypeScript 7.1.2.

- **Input:** `input.json` containing `{"configuration": {"files": ["hello.txt"]}}`, and `input-files/hello.txt` containing `hello archive\n` (14 bytes).
- **Original action:** Saved the original script as `zip.mts` and ran `node zip.mts`.
- **Original observed result:** Printed `TypeError: archiver is not a function` and left an empty 0-byte `output.zip`. The process exit code was 0 because the script catches the error and logs it with `main().catch(console.error);`.
- **Fixed action:** Saved the corrected script as `zip.mts` and ran `node zip.mts`.
- **Fixed observed result:** Printed `148 total bytes` and exited with code 0. Python's `zipfile` opened the 148-byte `output.zip`, found one entry named `hello.txt`, found no CRC errors, and read exactly `hello archive\n`.
- **Explanatory block:** Ran the corrected explanatory block with the same imports, added `hello archive\n` as `hello.txt`, and finalized it. It produced another valid 148-byte ZIP with the same entry and content.
- **TypeScript:** Ran `tsc --noEmit --strict --module nodenext --target es2022 --types node zip.mts`. The original failed with exit code 2 and `TS2349: This expression is not callable`. The corrected script exited with code 0 and no errors.

### Cost and environment

- Local documentation checks, npm installation, reproduction, and validation used free tools and packages. No local AWS calls or paid APIs were used.
- Pull request CI runs `plan (global)` and `plan (prod)`, which use the read-only AWS OpenID Connect (OIDC) role.
- After merge, the main-branch deploy job writes to AWS and invalidates the CloudFront cache.
- Billing was not checked and is unconfirmed.
