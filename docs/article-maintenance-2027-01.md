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

## git diff with Two Tags using simple-git TypeScript

- Article: [2023-05-15-git-diff-with-two-tags-using-simple-git-library-in-typescript.md](../content/blog/2023-05-15-git-diff-with-two-tags-using-simple-git-library-in-typescript.md)
- URL preserved: `/blog/2023-05-15-git-diff-with-two-tags-using-simple-git-library-in-typescript.html`
- Original publication date preserved: `2023-05-15T01:25:00-04:00`. Updated `lastmod` and `reviewed_at` to `2027-01-01`.

### Finding

High severity. Both examples in the post used a default import from `simple-git`, which simple-git 4 removed. The first example also imported the `SimpleGit` type as a runtime value.

- First example: changed `import simpleGit, { SimpleGit } from "simple-git";` to `import { simpleGit, type SimpleGit } from "simple-git";`.
- Cloning example: changed `import simpleGit from "simple-git";` to `import { simpleGit } from "simple-git";`.

### Source

[simple-git 4.0.0 changelog](https://github.com/steveukx/git-js/blob/0e9ebabd7116c01dfd98c58a5113733769e5028c/simple-git/CHANGELOG.md), checked on 2027-01-01:

> Removed previously available default export, now uses a consistently named `simpleGit` export.

The changelog shows the v4 replacement as follows:

```typescript
import { simpleGit } from "simple-git";
```

The [simple-git 4.3.0 changelog](https://github.com/steveukx/git-js/blob/c6820e3b130686d792a866cfe925635255129eee/simple-git/CHANGELOG.md) contains no entry restoring the default export in releases 4.0.1 through 4.3.0. simple-git 4.3.0 was the latest release on npm as of 2027-01-01. Its bundled readme uses `import { simpleGit, type SimpleGit, CleanOptions } from 'simple-git';`, and its type declarations export `simpleGit` as a value and the package's types with `export type *`.

### Local reproduction

Both versions were extracted directly from the article into separate directories under a temporary npm project. The project used Node.js 24.24.0, simple-git 4.3.0, @types/node 26.6.12, and TypeScript 7.1.2.

- **Input:** A local Git repository containing `hello.txt`. At tag `v1.0.0`, the file contained `hello from v1`, and at tag `v1.1.0`, it contained `hello from v1.1`. The current-repository example ran from inside this repository. The cloning example received the repository's local file URL.
- **Actions:** Joined the first three TypeScript blocks unchanged into `local.mts`, and saved the cloning function as `clone.mts` with a test-only call that passes the local repository and prints the result. Compiled each file with `tsc --noEmit --strict --skipLibCheck --module nodenext --moduleResolution nodenext --target es2022 --types node`, once with and once without `--verbatimModuleSyntax`. Then ran each file directly with `node`.
- **Original observed result:** Both examples failed TypeScript compilation with exit code 2 and `TS2349: This expression is not callable`, with and without `verbatimModuleSyntax`. With `verbatimModuleSyntax`, the first example also reported `TS1484: 'SimpleGit' is a type and must be imported using a type-only import when 'verbatimModuleSyntax' is enabled`. Both original examples exited with code 1 at runtime. The first reported `SyntaxError: The requested module 'simple-git' does not provide an export named 'SimpleGit'`. The cloning example reported `SyntaxError: The requested module 'simple-git' does not provide an export named 'default'`.
- **Fixed observed result:** Both corrected examples passed both TypeScript checks with exit code 0. Both ran with exit code 0 and printed a diff removing `hello from v1` and adding `hello from v1.1`. Each printed output exactly matched `git diff v1.0.0 v1.1.0`, followed by the additional newline that `console.log` adds.

The named `simpleGit` import was introduced in simple-git 4. The corrected imports are scoped to simple-git 4.x; older package versions were not tested for this fix.

### Cost and environment

- Local documentation checks, npm installation, reproduction, and validation used free tools and packages. No local AWS calls or paid APIs were used.
- Pull request CI runs `plan (global)` and `plan (prod)`, which use the read-only AWS OpenID Connect (OIDC) role.
- After merge, the main-branch deploy job writes to AWS and invalidates the CloudFront cache.
- Billing was not checked and is unconfirmed.
