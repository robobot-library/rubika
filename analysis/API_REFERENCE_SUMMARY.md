# Rubika 4.0.5 API reference extraction

A source-derived reference was generated from the decompiled client in this repository.

## Extraction result

- 239 logical RPC methods mapped from `NetworkHelperImpl`.
- 621 input/output and recursively referenced model definitions.
- 0 unresolved top-level input schemas.
- 0 unresolved top-level output schemas.
- RPC transport variants: 233 negotiated V5/V6, 1 fixed V5, 4 temporary-session V6, 1 legacy V4.

## What was extracted

For each logical RPC method, the generated reference records the method name, Java wrapper, transport path, input DTO, output DTO, declared fields, Java field types, structured JSON placeholders, and source file/line. Common request/response envelopes and observed status values are documented separately. A CSV index and machine-readable JSON catalogs are included.

## Download the complete reference

The complete Persian API reference and the compact source bundle with the reference integrated are attached to the successful Actions run below:

- [Successful decompile and API bundle workflow](https://github.com/robobot-library/rubika/actions/runs/48239747488)
- Artifact: `rubika-4.0.5-full-decompiled-source` (the complete Java/Smali/resources bundle produced by the workflow).
- In the ChatGPT conversation, download `Rubika_4_0_5_Decompiled_API_Documented.zip` for the compact Java/XML source plus all API reference documents.

## Important protocol caveats

- The logical RPC calls are multiplexed through a single HTTP POST endpoint; their method names are carried in the request envelope rather than being separate URL paths.
- Per-method output DTOs describe the decrypted response `data` object, not necessarily the outer encrypted HTTP response.
- JSON examples are structural placeholders derived from client DTOs, not packet captures or guaranteed accepted payloads.
- A DTO field's presence does not establish that it is always required. The server-side validation contract is not included in the APK.
- The APK contains the Android client, not Rubika's private server implementation, private database schema, production secrets, or proof that every client method is enabled for every account.

See the generated files in the compact API-documented ZIP for `API_SPEC_FA.md`, `API_CATALOG.json`, `API_CATALOG.csv`, `MODEL_SCHEMAS.json`, `MODEL_REFERENCE.md`, and `GO_IMPLEMENTATION_NOTES.md`.
