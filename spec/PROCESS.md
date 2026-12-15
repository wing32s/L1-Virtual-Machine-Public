# The L1 specification process

How L1's specifications are owned, changed, versioned and tested, modelled on the Java Community Process (JCP), and kept light enough for a small project (the plan). The specifications themselves are listed in [the registry](README.md).

## 1. Specifications

Every part of L1 that someone else might implement is a numbered **L1 Specification Request (LSR)**:
- the bytecode;
- the text code and its encodings;
- each source language's mapping to L1 (a *dialect*);
- each machine's binding of L1's services.

Each LSR has three parts, as each JCP specification does:

| Part | What it is | Its job |
|---|---|---|
| **Specification** | the normative documents the registry lists | says what is required, and nothing about how this repository does it |
| **Reference Implementation (RI)** | software that implements the specification | proves the specification can be built, and settles what an unclear sentence means until the text is fixed |
| **Technology Compatibility Kit (TCK)** | tests, with their expected results | what another implementation must pass to call itself compatible |

**The TCK is independent of the RI.** A TCK's expected results come from the specification's rules, or from the source language's or machine's own behaviour on real hardware or a faithful emulator, never from running the RI (the book, 9.5). A TCK tool doesn't import the RI's code: a bug they shared would pass unseen.

An implementation is a **consumer** (an interpreter: it runs L1), a **producer** (a compiler: it writes L1), or a **dialect front end** (a producer for one source language). Each kind has its own part of the TCK.

## 2. Roles

- **The Spec Lead** owns every LSR, approves every change and release, and rules on challenges. Today that is the project's owner (`registry.json`'s `lead`).
- **Maintainers** change an RI or a TCK, under the Spec Lead's approval.
- **Implementers** are anyone who builds a consumer, producer or front end, here or elsewhere. They need nothing but the specification and the TCK.

The JCP's Expert Groups and ballots aren't used: with one Spec Lead they would be ceremony. An LSR may get an expert group later, written in here when it does.

## 3. Stages

| Stage | Meaning | To move on |
|---|---|---|
| **Draft** | being written; anything may change | the documents are complete, the RI implements them, and a TCK exists |
| **Public Review** | complete, open for review; may still change | every normative statement is covered by the TCK, or listed as uncovered in the coverage report, and the RI passes the TCK |
| **Final** | released; changes only by errata or a maintenance release | |
| **Maintenance Release** | a Final LSR's next release, with its changes listed | as Final |

The Spec Lead moves an LSR from one stage to the next, by an approved plan.

## 4. Versions

**An LSR's version** is `major.minor`:
- A **major** version changes when a conforming implementation could stop conforming: a requirement added, removed or changed in meaning.
- A **minor** version changes for an addition no conforming implementation is affected by: a new optional feature, a new native ordinal, a new registered encoding.
- A Draft is `0.x`; the first Public Review is `1.0`.

**Errata** fix the text without changing what conforms: a wrong number in an example, a statement that contradicts the rest of the specification, a version left behind. They don't change the version. Each is listed in the registry with its ID and date.

**LSR 1 carries two more numbers:**
- **The baseline** is its major version. A changed contract record (an instruction's encoding or effect, a native's stack picture or errors) makes a new baseline. An added ordinal or a newly assigned byte is an extension, which a minor version lists.
- **The container format** is the object file's version byte. It changes when the file's layout does. A reader names the formats it reads; a writer writes the lowest format that holds what it writes.

## 5. Changes

A change to a specification, an RI or a TCK is a plan in `docs/plans`, approved by the Spec Lead before it is made. The plan names the LSRs and versions it changes.

**The documents lead** (the Spec Lead, December 13, 2026): plan, documents, implementation, corrections, in that order.
1. **The plan,** approved.
2. **The documents, before any code:** the normative text and its requirement IDs, the contract records, and in the same commit the new version: the registry's version, status and change-log entry (`spec/registry.json`), and each changed document's header. The RI and the TCK are then written from that text, never the text from them.
3. **The implementation and its tests,** built to the documents.
4. **Corrections:** what the implementation shows the documents got wrong is corrected in them, each correction named in the plan and in its commit. Until the plan closes, a correction amends that version's change-log entry and opens no new version. After it closes, a correction is an erratum or a new version, as section 4 says.

## 6. The documents

**Every document the registry lists starts with a header line,** right under its title:

    > **Specification:** LSR 1, *L1 bytecode*, version 1.2 (Maintenance Release). Normative. The registry.

It gives:
- the LSR, its title, its version and its stage, as the registry has them;
- whether the document is **normative** (it states requirements) or **informative** (background, history, references, plans, evidence).

the toolchain checks that the header agrees with the registry.

**Within a normative document:**
- **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT** and **MAY** have their usual meanings (RFC 2119), and only in capitals.
- A section that is background only says so on its first line: *(Informative.)*

**Assertion IDs.** Each normative statement gets an ID in brackets after it, as `[L1-8.4-3]`:
- the LSR's ID prefix (`registry.json`'s `id`);
- the number of the section it stands in;
- its order there.

Rules:
- An ID is never reused for a different requirement.
- A section that moves renumbers its IDs, and the change log says so.
- TCK tests name the IDs they check, and the toolchain reports the **coverage**: each ID, and the tests that check it, or none.

| LSR | ID prefix |
|---|---|
| 1 L1 bytecode | `L1` |
| 2 the text code and encodings | `TXT` |
| 3 Commodore BASIC V2 | `BV2` |
| 4 BASIC 3.5 | `B35` |
| 5 Atari BASIC | `ATB` |
| 6 QuickBASIC 4.5 | `QB` |
| 7 the C64 | `C64` |
| 8 the Plus/4 | `P4` |
| 9 the Atari | `A8` |

## 7. Challenges to the TCK

An implementer who believes a TCK test is wrong (it contradicts the specification, or expects what the specification leaves open) challenges it:
1. The challenge names the test, the LSR version and why.
2. The Spec Lead rules:
   - **upheld:** the test is fixed or excluded, and the next TCK release lists it. Until then, an implementation may claim compatibility with that test excluded, saying so;
   - **rejected:** the reason is recorded.

Challenges and rulings are listed in the registry's errata or change log of the LSR concerned.

## 8. Compatibility claims

An implementation is **compatible with an LSR version**, as a consumer, a producer or a dialect front end, on a named machine where that applies, when it passes that LSR's TCK for that version.

The claim is **self-certified**: the implementer runs the TCK and publishes the claim with its evidence file:
- the TCK's version;
- each test's result;
- the implementation's identity: a build hash or commit.

Nobody runs the TCK for anyone else. This repository's own claims will be listed in `spec/CLAIMS.md` (the plan's step 5) as the example.

## 9. Tools

- `python the toolchain checks the registry against the documents' headers and the assertion IDs; `--write` writes the registry's table in [README.md](README.md), and `--coverage` the coverage report. A test fails while any of them is out of date.
- An assertion ID in brackets, `[L1-7.1-1]`, states a rule where it stands; written without brackets, `L1-7.1-1`, it refers to one stated elsewhere.
- The TCKs' own tools are listed with their LSRs in the registry.
