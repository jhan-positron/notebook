# AMD vendor texts for the Zen 4 core: quotes and citations

Collected on 2026-11-30 for the CPU AMD EPYC 9654 ("Genoa", Family 19h Model 11h).

This file holds quotes from AMD documents and says what the documents do not state.
It draws no conclusion about any performance problem.

Why the texts were collected, as the task for this file states it: a loop runs about 2 % slower on this CPU for some placements of a stack array.
Per pass the loop reads 256 bytes (4 cache lines) of a key row that lies on 1 GiB pages, and it writes one 2-byte value to the stack array.
A few items below mention "the loop" only to say why a quote was included.

## Short version

- AMD's Zen 4 optimization guide and the register reference for this CPU were found and read, and two of the files had to come from Internet Archive copies of the official AMD addresses.
- They state the five data prefetchers, the L1 data cache layout, the forwarding rule on linear address bits 11:0, the queue sizes, the prefetch control register and all requested event definitions.
- They do not state how many streams a prefetcher tracks, what a prefetcher does at a 4 KiB page boundary, whether stores train a prefetcher, which address bits feed the way-predictor hash, or any penalty in cycles for a forwarding conflict.

## Words used here

- **SOG**: Software Optimization Guide, AMD's guide for one core generation.
- **PPR**: Processor Programming Reference, AMD's register and event reference for one processor model.
- **APM**: AMD64 Architecture Programmer's Manual, the manual for the instruction set. It is not specific to one core.
- **Zen 4**: the AMD core generation of the EPYC 9654. Zen 3 is the generation before it. Zen 5 is the generation after it.
- **Stepping B1 / B2**: two silicon revisions of Genoa. B1 has CPUID value 00A10F11h. B2 has CPUID value 00A10F12h.
- **DC**: the L1 data cache. **IC**: the L1 instruction cache.
- **LS unit**: the load-store unit, the part of the core that runs loads and stores.
- **LDQ / STQ**: load queue / store queue of the LS unit.
- **MAB**: Miss Address Buffer, the structure that tracks an L1 data cache miss until the line arrives.
- **STLF**: store-to-load forwarding. A load takes its data from an older store that still waits in the store queue.
- **Linear address**: the virtual address that a program uses.
- **utag**: micro-tag. A short hash of the linear address that the L1 data cache keeps per line. The core uses it to pick the cache way before the physical address is known.
- **Way predictor**: AMD's name for the utag lookup.
- **CCX**: core complex, the group of cores that share one L3 cache.
- **MSR**: model-specific register, read and written with the RDMSR and WRMSR instructions.
- **PMC**: performance monitor counter. "PMCx041" means the core event with event select 041h.
- **Unit mask**: the 8-bit field of an event that selects sub-events.
- **IBS**: Instruction Based Sampling, AMD's sampling facility that records data about one tagged operation.
- **PSF**: Predictive Store Forwarding. **SSBD**: Speculative Store Bypass Disable. Both are named in the register reference.
- **TLB / DTLB**: translation lookaside buffer, the cache of address translations. The DTLB is the one for data addresses.
- **SMT**: simultaneous multi-threading, two threads that run on one core.
- **NUMA node**: a group of cores together with the memory attached to them.
- **DRAM**: the main memory.
- **CPUID**: the instruction that reports the features of the processor.
- **AVX-512**: the CPU instruction set with 512-bit registers.
- **FLOP**: floating-point operation. **bfloat**: AMD's word for the 16-bit floating-point format bf16.
- **Op, macro op**: the internal operations into which the core breaks an instruction.
- **Erratum**: a documented deviation of the processor from its specification.
- **BIOS, firmware**: the software that sets up the machine before the operating system starts.
- **PDF page**: the sheet number inside the PDF file, counted from 1. The printed page number is given too when it differs.
- **Kbyte, Mbyte**: AMD's spelling of sizes. The CPUID fields in section B show that "32-Kbyte" means 32,768 bytes.

## Sources

Base folder of all local files: `/home/jhan/workspace/ai-runs/amd-mech-20261130-docs/`

### Documents

| Key | Title as printed on the document | Publication no. | Revision | Date | PDF pages | How much was read |
|---|---|---|---|---|---|---|
| SOG4 | Software Optimization Guide for the AMD Zen4 Microarchitecture | 57647 | 1.00 | January 2023 | 51 | All 51 pages. |
| PPR-B1 | Preliminary Processor Programming Reference (PPR) for AMD Family 19h Model 11h, Revision B1 Processors, volumes 1 to 6 | 55901 | 0.53 | May 4, 2023 | 314 + 277 + 93 + 10 + 618 + 27 = 1339 | Volume 1: the sections cited below, read in full. Volume 2: the load-store error tables. All six volumes: keyword search. |
| PPR-B2 | Processor Programming Reference (PPR) for AMD Family 19h Model 11h, Revision B2 Processors, volumes 1 to 6 | 55901 | 0.47 | Aug 28, 2024 | 316 + 277 + 95 + 10 + 620 + 12 = 1330 | Compared by script with PPR-B1 for every cited section. All six volumes: keyword search. |
| SOG3 | Software Optimization Guide for AMD EPYC 7003 Processors (Zen 3, other core generation) | 56665 | 3.00 | November 2020 | 55 | Cache, load-store and prefetch sections. Keyword search. |
| SOG5 | Software Optimization Guide for the AMD Zen5 Microarchitecture (other core generation) | 58455 | 1.00 | August 2024 | 64 | Cache, load-store and prefetch sections. Keyword search. |
| SOG2 | Software Optimization Guide for AMD EPYC 7002 Processors (Zen 2, other core generation) | 56305 | 3.02 | March 2020 | 45 | Keyword search only. |
| SOG1 | Software Optimization Guide for AMD Family 17h Processors (Zen 1, other core generation) | 55723 | 3.01 | February 2021 | 45 | Keyword search only. |
| APM1 | AMD64 Architecture Programmer's Manual Volume 1: Application Programming (not specific to one core) | 24592 | 3.25 | May 2026 | 396 | Keyword search and the cited passages. |
| APM2 | AMD64 Architecture Programmer's Manual Volume 2: System Programming (not specific to one core) | 24593 | 3.46 | October 2026 | 891 | Keyword search and the cited passages. |
| RG | Revision Guide for AMD Family 19h Models 10h-1Fh Processors (the errata list of Genoa) | 57095 | 1.05 | November 2025 | 94 | The errata list and erratum 1460. |
| WP | White Paper: Software Techniques for Managing Speculation on AMD Processors (not specific to one core) | 70628 (number on the AMD portal) | 5.09.23 | 5/09/2023 | 9 | Keyword search only. It has no statement on forwarding or on a predictor between loads and stores. It is not quoted below. |

### Where each file came from

| Key | URL of the download | Note |
|---|---|---|
| SOG4 | `https://web.archive.org/web/20250313151612id_/https://www.amd.com/content/dam/amd/en/documents/epyc-technical-docs/software-optimization-guides/57647.zip` | Internet Archive copy, taken on 2025-03-13, of the official AMD address. See the notes below. |
| PPR-B1 | `https://web.archive.org/web/20231222054129id_/https://www.amd.com/content/dam/amd/en/documents/processor-tech-docs/programmer-references/55901_B1_pub_053.zip` | Internet Archive copy, taken on 2023-12-22, of the official AMD address. See the notes below. |
| PPR-B2 | `https://docs.amd.com/api/khub/documents/h8vckCMYl_c9n1V2l1~4FA/content` | AMD documentation portal. Viewer page: `https://docs.amd.com/v/u/en-US/55901`. |
| SOG3 | `https://docs.amd.com/api/khub/documents/evLVi6~ZqtLjeStmBSVThA/content` | AMD documentation portal. |
| SOG5 | `https://docs.amd.com/api/khub/documents/RCLISlZoOyWkKA9SYwLLDQ/content` | AMD documentation portal. |
| SOG2 | `https://docs.amd.com/api/khub/documents/FV~LirVTUYeKqNKseox6aw/content` | AMD documentation portal. |
| SOG1 | `https://docs.amd.com/api/khub/documents/xR_iorwzNNLr_UtJSQ9RzA/content` | AMD documentation portal. |
| APM1 | `https://docs.amd.com/api/khub/documents/OdDzCKsU4uf~KbI1htdPvA/content` | AMD documentation portal. |
| APM2 | `https://docs.amd.com/api/khub/documents/LNBl5evreogi0r25VIFF2g/content` | AMD documentation portal. |
| RG | `https://docs.amd.com/api/khub/documents/LZ~6p62H~zRDhkNiPAE9NQ/content` | AMD documentation portal. |
| WP | `https://docs.amd.com/api/khub/documents/OJEWMABowiTsPL~bAIv77g/content` | AMD documentation portal. |

### Local files and checksums

| Key | Local file (below the base folder) | sha256 |
|---|---|---|
| SOG4 | `57647.zip` | `ddea915eec7a91e3fec51b4b3d50165243e2e4ccd00282c69abb14cf6ab98802` |
| SOG4 | `57647-unzipped/57647_1.00.pdf` | `de1cf52eb6e3bf91607912d1500c4ca25817348be5bdb7635db6e4417487e4d2` |
| SOG4 | `57647-unzipped/Zen4_Instruction_Latencies_version_1-00.xlsx` | `47fb193a94fddf4a5a73b91795f6d3a30a55cdd29a2f2de94599636709256c83` |
| PPR-B1 | `55901_B1_pub_053.zip` | `d1983086b657a0f16cf0f4251544735c77de1c1be15ae7fe4500335a1bb9d731` |
| PPR-B1 vol 1 | `55901_B1_pub_053-unzipped/55901_B1_pub_1.pdf` | `64ddb10a265ec5fb979429b4dd22f6d319ecb22adb46f0544cc55dfcbd4b435d` |
| PPR-B1 vol 2 | `55901_B1_pub_053-unzipped/55901_B1_pub_2.pdf` | `38ce968e345f615b2cf9326966bebd7adca7da9a99cd1f8bc8989b3b894bf204` |
| PPR-B1 vol 3 | `55901_B1_pub_053-unzipped/55901_B1_pub_3.pdf` | `a741817a576fc4ecd5ef0169e24387a75049e9ba137885b24d2e3bcd5e45298d` |
| PPR-B1 vol 4 | `55901_B1_pub_053-unzipped/55901_B1_pub_4.pdf` | `268f03ac1f8dce3fef339c6000f42e5e3517e9467a18c44f0060f5b503113e55` |
| PPR-B1 vol 5 | `55901_B1_pub_053-unzipped/55901_B1_pub_5.pdf` | `05cc4b1e408a21b6bd2b437060ce3e11c9fc39c9240903866ed2e7dc9d8cfa70` |
| PPR-B1 vol 6 | `55901_B1_pub_053-unzipped/55901_B1_pub_6.pdf` | `02bfdb04ee7def7bdd8c9f43a785a103aa49b817d945522426740c56c21f8791` |
| PPR-B2 | `55901.zip` | `e47c7461141fe424567ac14edfcedc6e5e85c9d3e23491f77795c0fbea385e8e` |
| PPR-B2 vol 1 | `55901-unzipped/55901_B2_pub_1.pdf` | `8ee7dce4a1e1c27b1489b88c315ef74348abbce2b67cdfee5004c779e7554193` |
| PPR-B2 vol 2 | `55901-unzipped/55901_B2_pub_2.pdf` | `d5e99a1c354e775dd17a1b3d9eb2a7753d217a08ff8a9f6fac0ec52b6c5f882f` |
| PPR-B2 vol 3 | `55901-unzipped/55901_B2_pub_3.pdf` | `a3e6a1bb13ef7b04cbd051d305fcbee37c4df613d007c34aaca08869527c4453` |
| PPR-B2 vol 4 | `55901-unzipped/55901_B2_pub_4.pdf` | `d6fa9ed1a94277d80bfe34ef6c6f8cac7a5bc737eb8854836feb57f5559367db` |
| PPR-B2 vol 5 | `55901-unzipped/55901_B2_pub_5.pdf` | `a56d1ae82e02ef85be0059e65863c623faa7188e03d7ca5e8d135aae5e245eae` |
| PPR-B2 vol 6 | `55901-unzipped/55901_B2_pub_6.pdf` | `1376f1cfb4c64f29fd66e2e21902f9fe76e7794cec3cf2f857bf319d51bdd015` |
| SOG3 | `56665.zip` | `51f0b563d2fe2a706bf0148e49291c60f6679f0c272be312f114444ad3fe8492` |
| SOG3 | `56665-unzipped/56665_3.00.pdf` | `f936f00703c714a62b5f7d8269f280ff00306c791720b68345fad7ab94a1938c` |
| SOG5 | `58455_1.00.zip` | `a9a9e04d910bccec33a00f6d89a4ed457c3d3555a46eceb5dd39e52da49543fe` |
| SOG5 | `58455_1.00-unzipped/58455_1.00.pdf` | `d32a1c0166578fc8008ecdfe0af5aa1b93d185e9999ac54897fdea5da9f2b7fc` |
| SOG2 | `56305.zip` | `70ad6f1437f34bf17d6202e1b2f6189b8540f408c941e5a4117a94552cdda0f0` |
| SOG2 | `56305-unzipped/56305-3.02.pdf` | `392ffc9262d0d8e7315bdc82eca57483f4db3619ce71137a414c9f474ddc89fb` |
| SOG1 | `55723_3.01_PUB.zip` | `d9c3a7daacab554e5ec8c1801301d7bccc9253488c4fad517886849a1c78de6e` |
| SOG1 | `55723_3.01_PUB-unzipped/55723_SOG_3.01_PUB.pdf` | `36f13e6276200531453d55aba5dc975a46d7888cb4ee27f642f0bea0e6ce608f` |
| APM1 | `apm/24592_3.25_APM_Vol1_PUB.pdf` | `aed9236b718ae86cdb49f7d628f4ebb1a4bdce1a012df6cf6aad6735776c8a38` |
| APM2 | `apm/24593_3.46_APM_Vol2.pdf` | `e4130d5aa26227b6a116d75af9e0f6e5adb4c034ff0d49a3c0fe73c3f49794cf` |
| RG | `revguide/57095-PUB_1.05.pdf` | `c279f4ee838329ea607a171988ca699f97be4dbc9f8ac11918ec37207c18326c` |
| WP | `whitepaper/70628-software-techniques-for-managing-speculation.pdf` | `d86742c1bf84c7c9a543e014a42152d525bd3cda05eb7f67b453fe5df72036a6` |

Beside every PDF there are two text files for searching:

- `<name>.pdf.txt` holds the text taken out with pypdf 6.12.2.
- `<name>.pdf.fitz.txt` holds the text taken out with PyMuPDF 1.27.2.3. It keeps words whole where pypdf splits them (pypdf writes "A VX" for "AVX").
- Both files mark each page with a line `===== PDF page N of M =====`.

Files named `*.headers.txt` hold the HTTP response headers of a download. Cookie lines were removed from them.

### Notes on availability

- **SOG4 is no longer served by AMD.** Four official addresses were tried on 2026-11-30. Three under `www.amd.com/content/dam/amd/en/documents/` returned HTTP status 404. The old address under `www.amd.com/system/files/TechDocs/` redirected to the start page of the portal `docs.amd.com`.
- The public document list of `docs.amd.com` had 14,168 entries on 2026-11-30. None of them is 57647. The uProf User Guide on that portal (publication 57368) still links to `https://docs.amd.com/v/u/en-US/57647`.
- The index of the Internet Archive lists four good copies of the official 57647.zip, taken on 2023-01-08, 2024-02-29, 2024-12-16 and 2025-03-13. All four have the same SHA-1 digest (`EBTXG7OY34YCAXV3JBSZFEOIEEWD5WCQ` in base32). The downloaded file has this digest too. So AMD served one unchanged file over that time. The same index records HTTP status 404 for these addresses on 2026-07-11.
- **PPR-B1 is no longer served by AMD.** The portal carries only revision 0.47 for stepping B2. The Internet Archive copy of 2023-12-22 has the SHA-1 digest `IJ3RBRX36ZRVABM5VYPQQOSW7DYIW72B` in base32. The downloaded file has this digest too.
- The portal lists PPR-B2 under the title "... Model 10h-1Fh, Revision A1 Processors". The six PDF files inside say "Model 11h, Revision B2" and "Rev 0.47 - Aug 28, 2024".
- The older address `.../epyc-technical-docs/programmer-references/55901_0_25.zip` answers with HTTP status 200, but the body is an AMD "Page not found" page in HTML. The body is kept as `55901_0_25.zip.NOT-A-ZIP-amd-page-not-found.html`.
- **Revision 0.25 of the PPR (October 6, 2022) was not obtained.** The only copy found is an attachment on `bugzilla.kernel.org`. That site refuses automated clients. This matters for section G, items G.13 to G.15.
- Which stepping the machine has was not checked here. The revision guide assigns CPUID 00A10F11h (Genoa-B1) to the "AMD EPYC 9004 Series Processors" and 00A10F12h (Genoa-B2) to the series "with AMD 3D V-Cache Technology" [RG, Table 2, PDF page 8]. The field "Stepping" of `lscpu` on the machine settles it.
- The two PPR revisions give the same text for every item quoted below, except where a note says otherwise. Section numbers and page numbers differ between the two.

### How the quotes were checked

- A script compared every block quote and every row of a "Verbatim text" table with the text of the cited PDF page. The comparison ignores white space.
- Text read from a table grid or from a figure is marked "(table)" or "(figure)" in its source line. Those items were read from a picture of the page.
- These pages were also checked by eye against a picture of the page: SOG4 pages 15, 16, 17, 18, 39, 40, 41 and 45, and PPR-B1 volume 1 pages 208 and 299.
- "[...]" inside a quote marks text that was left out.

## A. Hardware prefetchers of the data caches

### A.1 The guide lists prefetchers for three caches among the key features

> Prefetchers for L2 cache, L1 data cache, and L1 instruction cache

Source: [SOG4] 57647 rev 1.00, section 2.1 "Key Microarchitecture Features", PDF page 12.

### A.2 The L1 data cache section speaks of one hardware prefetcher, in the singular

> There is a hardware prefetcher that brings data into the L1 data cache to avoid misses.

Source: [SOG4] 57647 rev 1.00, section 2.6.2 "L1 Data Cache", PDF page 16.

### A.3 The guide gives the fill level only as a general rule

- L1 data prefetchers fetch lines into the L1 data cache and into the L2 cache.
- L2 data prefetchers fetch lines into the L2 cache.

> The AMD Zen4 microarchitecture implements data prefetch logic for its L1 data cache and L2 cache. In general, the L1 data prefetchers fetch lines into both the L1 data cache and the L2 cache, while the L2 data prefetchers fetch lines into the L2 cache.

Source: [SOG4] 57647 rev 1.00, section 2.12.1 "Prefetching of Data", PDF page 41.

### A.4 The guide names five data prefetchers

This list is the complete description of the prefetchers in the guide.

> The following prefetchers are included:
>
> • L1 Stream: Uses history of memory access patterns to fetch additional sequential lines in ascending or descending order.
>
> • L1 Stride: Uses memory access history of individual instructions to fetch additional lines when each access is a constant distance from the previous.
>
> • L1 Region: Uses memory access history to fetch additional lines when the data access for a given instruction tends to be followed by a consistent pattern of other accesses within a localized region.
>
> • L2 Stream: Uses history of memory access patterns to fetch additional sequential lines in ascending or descending order.
>
> • L2 Up/Down: Uses memory access history to determine whether to fetch the next or previous line for all memory accesses.

Source: [SOG4] 57647 rev 1.00, section 2.12.1 "Prefetching of Data", PDF page 41.

### A.5 The register reference names the same five prefetchers and the cache that each one fills

The register reference has one disable bit per prefetcher. The text of each bit says "into L1 cache" or "into L2 cache". The full register is in section F.

| Bits | Verbatim text |
|---|---|
| 5 | UpDown. Read-write. Reset: 0. Disable prefetcher that uses memory access history to determine whether to fetch the next or previous line into L2 cache for all memory accesses. |
| 3 | L2Stream. Read-write. Reset: 0. Disable prefetcher that uses history of memory access patterns to fetch additional sequential lines into L2 cache. |
| 2 | L1Region. Read-write. Reset: 0. Disable prefetcher that uses memory access history to fetch additional lines into L1 cache when the data access for a given instruction tends to be followed by a consistent pattern of other accesses within a localized region. |
| 1 | L1Stride. Read-write. Reset: 0. Disable stride prefetcher that uses memory access history of individual instructions to fetch additional lines into L1 cache when each access is a constant distance from the previous. |
| 0 | L1Stream. Read-write. Reset: 0. Disable stream prefetcher that uses history of memory access patterns to fetch additional sequential lines into L1 cache. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.15.2 "MSRs – MSRC000_xxxx", register MSRC000_0108, PDF page 208. Same text in PPR-B2 volume 1 (rev 0.47), PDF page 209.

### A.6 The guide advises software to match one of the five patterns

> For workloads that miss in the L1 or L2 caches, software may get improved performance if data structures are designed such that data access patterns match one of the above listed behaviors.

Source: [SOG4] 57647 rev 1.00, section 2.12.1 "Prefetching of Data", PDF page 41.

### A.7 The guide says that prefetchers can fetch data that is never used, and that some server variants have a control register

> While prefetcher logic has been tuned to improve performance in most cases, for some programs the access patterns may be hard to predict. This can lead to prefetching data that will not eventually be used causing excess cache and memory bandwidth usage. This can be the case for workloads with random access patterns or less regular access patterns such as some database applications, etc. For this reason, some server variants of the AMD Zen4 microarchitecture support a Prefetch Control MSR that can individually disable or enable the prefetchers. See Processor Programming Reference for details on CPUID enumeration and MSR details.

Source: [SOG4] 57647 rev 1.00, section 2.12.1 "Prefetching of Data", PDF pages 41-42.

### A.8 A hardware prefetch allocates a MAB entry of the load-store unit

The event that counts MAB allocations has one value for load and store allocations and one value for hardware prefetcher allocations. The full event is item G.5.

> Counts when a LS pipe allocates a MAB entry.
>
> 40h Hardware Prefetcher Allocations.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", event PMCx041, PDF page 286.

### A.9 Requests from the L1 data cache prefetchers are counted as prefetches that the L2 pipeline accepts

The three events PMCx070, PMCx071 and PMCx072 count "L2 prefetches accepted by L2 pipeline". One of their documented values selects requests from the L1 data cache hardware prefetchers. The full events are items G.13 to G.15.

> Counts all L2 prefetches accepted by L2 pipeline which hit in the L2 cache.
>
> E0h Counts requests generated from L1 DC Hardware Prefetchers.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", event PMCx070, PDF page 299.

### A.10 The L2 request event counts hardware prefetches in two of its bits

> 7 RdBlkL. Read-write. Data Cache Reads (including hardware and software prefetch).
>
> 1 L2HwPf: L2 Prefetcher. Read-write. All prefetches accepted by L2 pipeline, hit or miss. Types of PF and L2 hit/miss broken out in a separate perfmon event

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", event PMCx060, PDF page 298.

### A.11 The Zen 3 guide has the same list of five prefetchers (other core generation)

The Zen 3 guide describes the five prefetchers with the same words as the Zen 4 guide.

> • L1 Stream: Uses history of memory access patterns to fetch additional sequential lines in ascending or descending order.

Source: [SOG3] 56665 rev 3.00, section 2.12.1 "Prefetching of Data", PDF page 44 (printed page 48). The rest of the list is on PDF page 45 (printed page 49).

The Zen 1 guide [SOG1] and the Zen 2 guide [SOG2] have no section on data prefetchers. A search for "stream" and "stride" in both finds no prefetcher text.

### A.12 The Zen 5 guide adds one sentence on the stride prefetcher (other core generation)

This sentence is in the Zen 5 guide. It is not in the Zen 4 guide.

> • L1 Stride: Uses memory access history of individual instructions to fetch additional lines when each access is a constant distance from the previous. The stride prefetcher can also recognize a "jump” in the stride pattern if the jump distance is a constant and the jump occurs at a regular interval. This pattern is commonly used when performing 2-dimensional array accesses.

Source: [SOG5] 58455 rev 1.00, section 2.12.1 "Prefetching of Data", PDF page 53.

### A.13 The prefetch section is silent on page sizes, and the address translation section says where 1-Gbyte pages are held

The key rows of the loop lie on 1 GiB pages. The guide states which translation buffers hold 1-Gbyte page entries.

> The fully-associative L1 data TLB (DTLB) provides 72 entries that hold 4-Kbyte, 16-Kbyte, 2-Mbyte, or 1-Gbyte page entries.
>
> The L2 DTLB provides a unified 24-way set-associative L2 DTLB with 3072 entries capable of holding 4-Kbyte pages, 16-Kbyte, 2-Mbyte pages, and page-directory entries (PDEs) used to speed up table walks. 1-Gbyte pages are only cached in the L1 DTLB.
>
> The PDC can also hold 1-Gbyte pages evicted from the L1 DTLB.

Source: [SOG4] 57647 rev 1.00, sections 2.7.1 "L1 Translation Lookaside Buffers", 2.7.2 "L2 Translation Lookaside Buffers" and 2.7.3 "Hardware Page Table Walkers", PDF page 19.

"PDC" is the Page Directory Cache of the page table walker. The guide gives it 64 entries on the same page.

### A.14 What the texts state for each prefetcher

Each cell repeats a quote of A.4 or A.5, or says "not stated". "Not stated" means that no document listed under "Sources" has a statement.

| Question | L1 Stream | L1 Stride | L1 Region | L2 Stream | L2 Up/Down |
|---|---|---|---|---|---|
| Access pattern that it follows | "sequential lines in ascending or descending order" | "each access is a constant distance from the previous" | "a consistent pattern of other accesses within a localized region" | "sequential lines in ascending or descending order" | "the next or previous line for all memory accesses" |
| Trained by loads only, or by stores too | not stated. The text says "memory access" | not stated. The text says "memory access" | not stated. The text says "data access" | not stated. The text says "memory access" | not stated. The text says "all memory accesses" |
| Trained by cache misses only, or by every access | not stated | not stated | not stated | not stated | not stated |
| Tracks by instruction or by memory address | not stated. Text: "history of memory access patterns" | by instruction: "memory access history of individual instructions" | starts from an instruction: "the data access for a given instruction" | not stated. Text: "history of memory access patterns" | not stated |
| Number of streams or entries | not stated | not stated | not stated | not stated | not stated |
| Behaviour at a 4 KiB page boundary | not stated | not stated | not stated | not stated | not stated |
| Cache that it fills | "into L1 cache" [A.5]. In general L1 and L2 [A.3] | "into L1 cache" [A.5]. In general L1 and L2 [A.3] | "into L1 cache" [A.5]. In general L1 and L2 [A.3] | "into L2 cache" [A.5] | "into L2 cache" [A.5] |
| Distance or number of lines ahead | not stated | not stated | not stated | not stated | not stated |
| Size of the region, largest stride | does not apply | largest stride not stated | region size not stated | does not apply | does not apply |
| Throttling | not stated | not stated | not stated | not stated | not stated |
| Disable bit in MSR C000_0108 | bit 0 | bit 1 | bit 2 | bit 3 | bit 5 |

## B. L1 data cache and the way predictor

### B.1 Size, associativity and operations per cycle

- The L1 data cache has 32 Kbyte and 8 ways.
- It takes up to three memory operations per cycle.
- At most two of them may be stores.

> The processor contains a 32-Kbyte, 8-way set associative L1 data cache. This is a write-back cache that supports up to three memory operations per cycle. All three may be loads, but at most two may be 256-bit or 128-bit loads. Up to two may be stores, but at most one may be a 256-bit or 128-bit store. In addition, the L1 cache is protected from bit errors through the use of ECC.

Source: [SOG4] 57647 rev 1.00, section 2.6.2 "L1 Data Cache", PDF page 16.

### B.2 Load-to-use latency

> The L1 data cache has a 4- or 5-cycle integer load-to-use latency, and a 7- or 8-cycle FPU load-to-use latency.

Source: [SOG4] 57647 rev 1.00, section 2.6.2 "L1 Data Cache", PDF page 16.

### B.3 The CPUID fields give 32 KB, 8 ways, 64-byte lines and 64 sets

| Bits | Verbatim text |
|---|---|
| 31:24 | L1DcSize. Read-only. Reset: Fixed,32. L1 data cache size in KB. |
| 23:16 | L1DcAssoc. Read-only. Reset: Fixed,08h. L1 data cache associativity. |
| 15:8 | L1DcLinesPerTag. Read-only. Reset: Fixed,01h. L1 data cache lines per tag. |
| 7:0 | L1DcLineSize. Read-only. Reset: Fixed,64. L1 data cache line size in bytes. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.14.1 "CPUID Instruction Functions", `CPUID_Fn80000005_ECX [L1 Data Cache Identifiers]`, PDF page 114. Same text in PPR-B2 volume 1, PDF page 115.

| Bits | Verbatim text |
|---|---|
| 31:0 | CacheNumSets: cache number of sets. Read-only. Reset: Fixed,0000_003Fh. Cache number of sets is CacheNumSets + 1. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.14.1 "CPUID Instruction Functions", `CPUID_Fn8000001D_ECX_x00 [Cache Properties (DC)]`, PDF page 128. Same text in PPR-B2 volume 1, PDF page 129.

- The value 3Fh plus 1 gives 64 sets.
- 64 sets times 8 ways times 64 bytes is 32,768 bytes.
- 64 sets need 6 index bits. The guide names bits 11:6 as the index [B.6].

### B.4 The cache has banks, and the bank of an access depends on address bits 5:3, the access size and the way

A bank conflict between loads makes one load run again. The guide says this looks like a load with a longer latency.

> The L1 DC provides multiple access ports using a banked structure. The read ports are shared by three load pipes and victim reads. Store commits utilize separate write ports. Which DC banks are accessed is determined by address bits 5:3 by the access, the size of the access, and the DC way. DC way is determined using the linear-address-based utag/way-predictor (see section below). Port or bank conflicts can result in performance degradation due to the need to re-flow one of the conflicting loads, which will appear as a longer-latency load.

Source: [SOG4] 57647 rev 1.00, section 2.6.2.1 "Bank Conflicts", PDF page 17.

### B.5 Small or misaligned stores use the banks and ports least efficiently

The loop writes 2-byte values. The guide makes a statement about stores below doubleword size (4 bytes).

> • Stores that are misaligned or less than doubleword size use banks and ports least efficiently
>
> • Aligned loads to consecutive addresses will never have bank conflicts with each other. In a loop that streams through multiple regions, consider unrolling the loop and placing up to three loads (two if floating point) from each stream together to reduce bank conflicts.

Source: [SOG4] 57647 rev 1.00, section 2.6.2.1 "Bank Conflicts", PDF page 17.

### B.6 The way predictor: the complete text of the Zen 4 guide

The guide says four things.

- Each cache line carries a utag, a hash of the linear address that first accessed the line. A load uses the utag to read one way in place of all 8 ways.
- The utag can be wrong in both directions. In both cases the core sends a fill request to the L2 cache.
- Two linear addresses that map to one physical address cause L1 misses for each other.
- Two linear addresses that do NOT map to one physical address can conflict too, when their hashes are equal. Then only one of the two lines is accessible at a given index.

> The L1 data cache tags contain a linear-address-based microtag (utag) that tags each cache line with the linear address that was used to access the cache line initially. Loads use this utag to determine which way of the cache to read using their linear address, which is available before the load's physical address has been determined via the TLB. The utag is a hash of the load's linear address. This linear address based lookup enables a very accurate prediction of the way the cache line is located in prior to a read of the cache data. This allows a load to read just a single cache way instead of all 8, saving power and reducing bank conflicts.
>
> It is possible for the utag to be wrong in both directions: it can predict hit when the access will miss, and it can predict miss when the access could have hit. In either case, a fill request to the L2 cache is initiated and the utag is updated when L2 responds to the fill request.
>
> Linear aliasing occurs when two different linear addresses are mapped to the same physical address. This can cause performance penalties for loads and stores to the aliased cache lines. A load to an address that is valid in the L1 DC but under a different linear alias will see an L1 DC miss, which requires an L2 cache request to be made. The latency will generally be no larger than that of an L2 cache hit. However, if multiple aliased loads or stores are in-flight simultaneously, they each may experience L1 DC misses as they update the utag with a particular linear address and remove another linear address from being able to access the cache line.
>
> It is also possible for two different linear addresses that are NOT aliased to the same physical address to conflict in the utag, if they have the same linear hash. At a given L1 DC index (11:6), only one cache line with a given linear hash is accessible at any time; any cache lines with matching linear hashes are marked invalid in the utag and are not accessible.

Source: [SOG4] 57647 rev 1.00, section 2.6.2.3 "Linear Address UTAG/Way-Predictor", PDF page 18.

The address bits that enter the hash are not stated. The only bits named are 11:6, the index of the cache set.

### B.7 The Zen 5 guide spells out that the index bits are bits of the linear address (other core generation)

> It is also possible for two different linear addresses that are NOT aliased to the same physical address to conflict in the utag, if they have the same linear hash. At a given L1 DC index (bits [11:6] of the linear address), only one cache line with a given linear hash is accessible at any time; any cache lines with matching linear hashes are marked invalid in the utag and are not accessible.

Source: [SOG5] 58455 rev 1.00, section 2.6.2.3 "Linear Address UTAG/Way-Predictor", PDF page 22.

### B.8 The same way-predictor text stands in the guides of Zen 1, Zen 2, Zen 3 and Zen 5

- All five guides say "The utag is a hash of the load's linear address."
- None of the five guides names the address bits of the hash.
- Pages: SOG1 PDF page 18, SOG2 PDF page 18 (printed page 24), SOG3 PDF pages 21-22 (printed pages 25-26), SOG5 PDF pages 21-22.

> The utag is a hash of the load's linear address.

Source: [SOG3] 56665 rev 3.00, section 2.6.2.2 "Linear address utag/way-predictor", PDF page 21 (printed page 25).

### B.9 The block diagram of the load-store unit places the microtags beside the data TLB

Figure 7 has one box with this label:

> L1/L2 DTLB and Data Cache Microtags

Source: [SOG4] 57647 rev 1.00, section 2.12 "Load-Store Unit", Figure 7 "Load-Store Unit" (figure), PDF page 40.

## C. Store-to-load forwarding and memory dependence

### C.1 Loads may pass older loads and older stores that do not conflict

> The LS unit dynamically reorders operations, supporting both loads bypassing older loads and loads bypassing older non-conflicting stores. The LS unit ensures that the processor adheres to the architectural load and store ordering rules as defined by the AMD64 architecture.

Source: [SOG4] 57647 rev 1.00, section 2.12 "Load-Store Unit", PDF page 39.

### C.2 The rule for forwarding: an older store must hold all bytes of the load

- The store must contain all bytes of the load.
- The data of the store must be available in the store queue.
- The load needs no special alignment.

> The LS unit supports store-to-load forwarding (STLF) when there is an older store that contains all of the load's bytes, and the store's data has been produced and is available in the store queue. The load does not require any particular alignment relative to the store or to the 64B load alignment boundary as long as it is fully contained within the store.

Source: [SOG4] 57647 rev 1.00, section 2.12 "Load-Store Unit", PDF pages 39-40.

### C.3 The processor decides forwarding eligibility on linear address bits 11:0

This is the only statement of the guide on address bits and forwarding. The guide gives an advice. It does not say what happens when the advice is not followed.

> The processor uses linear address bits 11:0 to determine STLF eligiblity. Avoid having multiple stores with the same 11:0 address bits, but to different addresses (different 47:12 bits) in-flight simultaneously where a load may need STLF from one of them. Loads that follow stores to similar address space should be grouped closely together, when possible.

Source: [SOG4] 57647 rev 1.00, section 2.12 "Load-Store Unit", PDF page 40.

The spelling "eligiblity" is in the original.

The same rule stands in the guides of the other generations:

- SOG3, PDF page 42 (printed page 46): the same words.
- SOG1, PDF page 33, and SOG2, PDF page 33 (printed page 39): "address bits 11:0", without the word "linear".
- SOG5, PDF page 50: "different 56:12 bits" in place of "different 47:12 bits".

### C.4 The register reference defines a "store-to-load conflict" for event PMCx024

- A conflict is a load that could not complete because of an older store that cannot forward.
- The text names the most common case: the load overlaps the store only partly.

> 1 StliOther. Read-write. Reset: 0. Store-to-load conflicts: A load was unable to complete due to a non-forwardable conflict with an older store. Most commonly, a load's address range partially but not completely overlaps with an uncompleted older store. Software can avoid this problem by using same-size and same-alignment loads and stores when accessing the same data. Vector/SIMD code is particularly susceptible to this problem; software should construct wide vector stores by manipulating vector elements in registers using shuffle/blend/swap instructions prior to storing to memory, instead of using narrow element-by-element stores.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", event PMCx024, PDF page 284. Same text in PPR-B2 volume 1, PDF page 286.

### C.5 The register reference has a counter of forwarding hits

> Number of STLF hits.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", event PMCx035, PDF page 285.

### C.6 The register reference names two switches for speculation between loads and stores

The register SPEC_CTRL has one bit that disables Predictive Store Forwarding and one bit that disables Speculative Store Bypass. The register reference does not describe the predictor behind them.

| Bits | Verbatim text |
|---|---|
| 7 | PSFD: Predictive Store Forwarding Disable. Read-write. Reset: 0. 1=Disable predictive store forwarding. |
| 2 | SSBD. Read-write. Reset: 0. Speculative Store Bypass Disable. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.15.1 "MSRs - MSR0000_xxxx", `MSR0000_0048 [Speculative Control] (Core::X86::Msr::SPEC_CTRL)`, PDF page 141. Same text in PPR-B2 volume 1, PDF page 142.

The instance line of this register reads `_ccd[11:0]_lthree0_core[7:0]_thread[1:0]; MSR0000_0048`. It has the thread parameter. So the register exists once per thread [F.3].

CPUID reports the two switches and one more feature with "Predictive Store Forwarding" in its name:

| Bits | Verbatim text |
|---|---|
| 28 | PSFD. Read-only. Reset: Fixed,1. Predictive Store Forward Disable. See Core::X86::Msr::SPEC_CTRL[PSFD]. |
| 24 | SSBD: Speculative Store Bypass Disable. Read-only. Reset: Fixed,1. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.14.1 "CPUID Instruction Functions", `CPUID_Fn80000008_EBX [Extended Feature Extensions ID EBX]`, PDF page 120. Same text in PPR-B2 volume 1, PDF page 121.

| Bits | Verbatim text |
|---|---|
| 18 | EPSF. Read-only. Reset: 1. Enhanced Predictive Store Forwarding supported. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.14.1 "CPUID Instruction Functions", `CPUID_Fn80000021_EAX [Extended Feature 2 EAX]`, PDF page 136. Same text in PPR-B2 volume 1, PDF page 137.

### C.7 The architecture manual describes speculative store bypass (not specific to Zen 4)

- A load may read memory before older stores have completed.
- The processor corrects the load when this was wrong.
- With SSBD set, a load returns speculative data only when no older store has an unknown address.

> Speculative Store Bypass Disable (SSBD). Bit 2. Setting this bit to 1 prevents load-type instructions from speculatively bypassing older store instructions whose final address have not yet been resolved.
>
> As specified in Section 7.1.1 “Read Ordering,” on page 189, loads from memory marked with the proper memory type can read memory out-of-order, speculatively and before older stores have completed. This means it is possible for a load to read and pass forward, in a speculative manner, previous values of the memory location. The processor has logic to correct this occurrence and provide the proper in-order load response to the program. However, this mis-speculation may have resulted in microarchitectural side effects. When SSBD is set to 1, the processor can return speculative load data only if there are no older stores with unknown addresses.

Source: [APM2] 24593 rev 3.46, section 3.2.9 "Speculation Control Registers", PDF page 133 (printed page 69).

### C.8 The architecture manual describes Predictive Store Forwarding as a predictor of load-store relations (not specific to Zen 4)

This is the only vendor statement found on a predictor that links loads to stores. It says the prediction uses past behaviour. It gives no structure, no size and no index.

> Predicted Store Forward Disable (PSFD). Bit 7. Setting this bit disables Predictive Store Forwarding (PSF).
>
> As specified in Section 7.1.1 “Read Ordering,” on page 189, write data for cacheable memory types can be forwarded to read instructions before that data is actually written to memory, via a mechanism called store-to-load forwarding. PSF expands on store-to-load forwarding via a mechanism that predicts the relationship between loads and stores based on past behavior, without waiting for their address calculations to complete. Like other forms of speculative store bypass, an incorrect prediction may result in microarchitectural side effects. PSF speculation can be disabled by setting PSFD.
>
> The PSF feature is also disabled when SPEC_CTRL[SSBD] is set. However, SSBD disables both PSF and speculative store bypass, while PSFD only disables PSF.

Source: [APM2] 24593 rev 3.46, section 3.2.9 "Speculation Control Registers", PDF page 134 (printed page 70).

### C.9 The architecture rules for read ordering (not specific to Zen 4)

- Reads may run ahead of writes.
- A read from the same location as an earlier write may not run ahead of that write.
- For cacheable memory the write data can be forwarded to the read.

> • Reads can be reordered ahead of writes. Reads are generally given a higher priority by the processor than writes because instruction execution stalls if the read data required by an instruction is not immediately available. Allowing reads ahead of writes usually maximizes software performance.
>
> • A read cannot be reordered ahead of a prior write if the read is from the same location as the prior write. In this case, the read instruction stalls until the write instruction completes execution. The

Source: [APM2] 24593 rev 3.46, section 7.1.1 "Read Ordering", PDF page 253 (printed page 189).

The sentence continues on the next page:

> read instruction requires the result of the write instruction for proper software operation. For cacheable memory types, the write data can be forwarded to the read instruction before it is actually written to memory.

Source: [APM2] 24593 rev 3.46, section 7.1.1 "Read Ordering", PDF page 254 (printed page 190).

### C.10 The architecture manual warns that forwarding may need matched addresses, sizes and alignment (not specific to Zen 4)

> Store-to-load dependencies occur when data is stored to memory, only to be read back shortly thereafter. Hardware implementations of the architecture may contain means of accelerating such store-to-load dependencies, allowing the load to obtain the store data before it has been written to memory. However, this acceleration might be available only when the addresses and operand sizes of the store and the dependent load are matched, and when both memory accesses are aligned. Performance is typically optimized by avoiding such dependencies altogether and keeping the data, including temporary variables, in registers.

Source: [APM1] 24592 rev 3.25, section 3.10.8 "Avoid Store-to-Load Dependencies", PDF page 146 (printed page 108).

### C.11 No penalty in cycles is stated

- No document gives a latency in cycles for a forwarded load.
- No document gives a penalty in cycles for a load that matches a store in bits 11:0 but not in the upper bits.
- No document gives a penalty in cycles for the "store-to-load conflict" of C.4.
- The companion spreadsheet of the guide (`Zen4_Instruction_Latencies_version_1-00.xlsx`) holds no text with the words "forward" or "STLF".

## D. Sizes of the load-store unit

### D.1 Three memory operations per cycle, at most two of them stores

> The load-store (LS) unit handles data accesses. The LS unit contains three largely independent pipelines enabling the execution of three memory operations per cycle. All three memory operations can be loads, with a separate maximum of two 128- or 256-bit loads. A maximum of two of the memory operations can be stores, with a maximum of one store if the store is a 128- or 256-bit store.

Source: [SOG4] 57647 rev 1.00, section 2.12 "Load-Store Unit", PDF page 39.

The block diagram of the core carries the labels "3 loads per cycle" and "2 stores per cycle".

> 3 loads per cycle 2 stores per cycle

Source: [SOG4] 57647 rev 1.00, section 2.5 "Processor Block Diagram", Figure 4 "AMD Zen4 CPU Core Block Diagram" (figure), PDF page 15.

### D.2 Load queue: 48 uncompleted loads and 88 completed loads

> The LS unit includes a load queue (LDQ). The LDQ receives load operations at dispatch. Loads leave the LDQ when the load has completed and delivered data to the integer unit or the floating-point unit. The LS can track up to 48 uncompleted loads and up to 88 completed loads.

Source: [SOG4] 57647 rev 1.00, section 2.12 "Load-Store Unit", PDF page 39.

### D.3 Store queue: 64 entries

> The LS unit utilizes a 64-entry store queue (STQ) which holds stores from dispatch until the store data can be written to the data cache.

Source: [SOG4] 57647 rev 1.00, section 2.12 "Load-Store Unit", PDF page 39.

### D.4 Miss Address Buffer: 24 cache misses in flight

> The LS unit can track up to 24 outstanding in-flight cache misses in the Miss Address Buffer (MAB).

Source: [SOG4] 57647 rev 1.00, section 2.12 "Load-Store Unit", PDF page 40.

### D.5 What a MAB entry is used for

The guide gives only the sentence of D.4. The register reference adds four statements.

- A load-store pipe allocates MAB entries. The event text names two kinds of allocation: "Load Store Allocations" and "Hardware Prefetcher Allocations" [A.8, G.5].
- An allocated MAB is an L1 data cache miss in flight:

> This event counts the in-flight L1 data cache misses (allocated Miss Address Buffers) each cycle.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", event `PMCx05F [Count of Allocated Mabs]`, PDF page 288. Same text in PPR-B2 volume 1, PDF page 290.

- A load or a store that misses can hit a MAB that is already allocated. Then it allocates no MAB of its own. The sampling register IBS_OP_DATA3 reports this case, and it reports how many MABs were in use:

| Bits | Verbatim text |
|---|---|
| 31:26 | IbsOpDcMissOpenMemReqs: outstanding memory requests on DC fill. Read-write,Volatile. Reset: 00h. The number of allocated, valid DC MABs when the MAB corresponding to a tagged DC miss op is deallocated. Includes the MAB allocated by the sampled op. 00000b=No information provided. |
| 16 | DcMissNoMabAlloc: DC miss with no MAB allocated. Read-write,Volatile. Reset: 0. 1=The tagged load or store operation hit on an already allocated MAB. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.15.4 "MSRs - MSRC001_1xxx", `MSRC001_1037 [IBS Op Data 3] (Core::X86::Msr::IBS_OP_DATA3)`, PDF page 270. Same text in PPR-B2 volume 1, PDF page 272.

- A software prefetch instruction can match an allocated buffer too:

> 1 MabMchCnt. Read-write. Reset: 0. Software PREFETCH instruction saw a match on an already-allocated miss request buffer.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", event `PMCx052 [Ineffective Software Prefetches]`, PDF page 287.

No text says how the 24 entries are divided between demand misses and hardware prefetches.

### D.6 Sharing between the two threads of a core

The guide defines three kinds of sharing.

> • Competitively Shared: Resource entries are assigned on demand. A thread may use all resource entries.
>
> • Watermarked: Resource entries are assigned on demand. When in two-threaded mode a thread may not use more resource entries than are specified by a watermark threshold.
>
> • Statically Partitioned: Resource entries are partitioned when entering two-threaded mode. A thread may not use more resource entries than are available in its partition.

Source: [SOG4] 57647 rev 1.00, section 2.14 "Simultaneous Multi-Threading", PDF page 44.

Table 4 of the guide puts one "X" in each row. These rows matter here:

| Resource (row name as printed) | Column that holds the "X" |
|---|---|
| L1 Data Cache | Competitively Shared |
| DTLB | Competitively Shared |
| L2 Cache | Competitively Shared |
| L3 Cache | Competitively Shared |
| Load Queue | Watermarked |
| Memory Request Buffers | Watermarked |
| Write Combining Buffer | Watermarked |
| Store Queue | Statically Partitioned |
| Retire Queue | Statically Partitioned |

Source: [SOG4] 57647 rev 1.00, section 2.14 "Simultaneous Multi-Threading", Table 4 "Resource Sharing" (table), PDF page 45.

- The watermark thresholds are not stated.
- The name "Memory Request Buffers" appears only in Table 4. The guide does not say whether it means the Miss Address Buffer.
- The prefetchers are not a row of Table 4.

### D.7 The retire queue holds 320 macro ops, or 160 per thread

The retire control unit tracks all operations in flight. Loads and stores are among them.

> The retire control unit (RCU) tracks the completion status of all outstanding operations (integer, load/store, and floating-point) and is the final arbiter for exception processing and recovery. The unit can receive up to 6 macro ops dispatched per cycle and track up to 320 macro ops in-flight in non-SMT mode or 160 per thread in SMT mode.

Source: [SOG4] 57647 rev 1.00, section 2.10.3 "Retire Control Unit", PDF page 33.

### D.8 The error-report table gives the width of the entry numbers

The machine-check registers of the load-store unit report the entry that had an error. The table gives 6 bits for a store queue entry, 6 bits for a load queue entry and 5 bits for a MAB entry.

> STQ [17] 0 [16] 1 [15:6] Reserved [5:0] STQ entry index
>
> LDQ [17] 0 [16] 1 [15:6] Reserved [5:0] LDQ entry index

Source: [PPR-B1 vol 2] 55901 rev 0.53, section 3.2.5.1 "LS", Table 50 "MCA_SYND_LS", PDF page 40.

> [15:5] Reserved [4:0] MAB entry index

Source: [PPR-B1 vol 2] 55901 rev 0.53, section 3.2.5.1 "LS", Table 50 "MCA_SYND_LS", PDF page 41.

- A 6-bit number can name 64 entries. A 5-bit number can name 32 entries.
- The guide gives 64 store queue entries [D.3] and 24 MAB entries [D.4].

## E. L2 cache and L3 cache

### E.1 L2 cache: 1 Mbyte, 8 ways, inclusive of L1, at least 14 cycles

> The AMD Zen4 microarchitecture implements a unified 8-way set associative write-back L2 cache per core. This on-die L2 cache is inclusive of the L1 caches in the core. The L2 cache size is 1 Mbyte (some processor configurations only have 512 Kbytes) with a variable load-to-use latency of no less than 14 cycles. The L2 to L1 data path is 32 bytes wide.

Source: [SOG4] 57647 rev 1.00, section 2.6.3 "L2 Cache", PDF page 18.

A line has 64 bytes [B.3]. The path from L2 to L1 is 32 bytes wide. The guide does not say how many cycles the transfer of one line takes.

### E.2 L3 cache: up to 32 MB, 16 ways, shared by eight cores, filled by L2 victims

- A core that misses in its L2 and in the L3 can get the line from the L2 of another core of the same complex.
- The average load-to-use latency of the L3 is 50 cycles.

> The AMD Zen4 microarchitecture implements an up to 32-MB L3 cache (depending on SOC configuration) that is 16-way set associative and shared by eight cores inside a CPU complex. The L3 is a write-back cache populated by L2 victims. On L3 hit, lines are invalidated from the L3 if the hit was from a store or the line was read by just one core. Lines remain in the L3 on L3 hits for code fetches or if the line has been read by multiple cores. The L3 maintains shadow tags for each L2 cache in the complex. If a core misses in its local L2 and also in the L3, the shadow tags are consulted. If the shadow tags indicate that the data resides in another L2 within the complex, a cache-to-cache transfer is initiated within the complex. The L3 has an average load-to-use latency of 50 cycles.

Source: [SOG4] 57647 rev 1.00, section 2.6.4 "L3 Cache", PDF page 18.

### E.3 An L3 hit invalidates the line in the L3 in two cases

The quote of E.2 names the two cases: "On L3 hit, lines are invalidated from the L3 if the hit was from a store or the line was read by just one core." The guide does not say more about it.

### E.4 Latency to add for a load, by cache level

> — GPR destination register
>
> • L1 Data Cache hit: add 4 cycles
>
> • L2 Cache hit: add 14 cycles (may vary by product)
>
> • L3 Cache hit: add an average of 50 cycles (may vary by product)
>
> — FP/SIMD destination register
>
> • L1 Data Cache hit: add 7 cycles
>
> • L2 Cache hit: add 17 cycles (may vary by product)
>
> • L3 Cache hit: add an average of 53 cycles (may vary by product)

Source: [SOG4] 57647 rev 1.00, Appendix A, section A.1 "Instruction Latency Assumptions", PDF page 48.

The same list adds one cycle for a misaligned operand and one cycle for a 512-bit load [H.3]. No latency is given for a load that is served from DRAM.

### E.5 The path of an L1 miss in the block diagram

Figure 7 draws an arrow from the box "MAB" to the label "L2 requests". It draws a two-way arrow between the data cache and the label "L2 read/write 32 byte data".

> L2 requests

Source: [SOG4] 57647 rev 1.00, section 2.12 "Load-Store Unit", Figure 7 "Load-Store Unit" (figure), PDF page 40.

The way-predictor text says the same for a wrong utag: "In either case, a fill request to the L2 cache is initiated" [B.6].

### E.6 The CPUID fields give 1 MB, 8 ways, 2048 sets for the L2, and mark the L2 as inclusive

| Bits | Verbatim text |
|---|---|
| 31:16 | L2Size. Read-only. Reset: Fixed,0400h. L2 cache size in KB. |
| 15:12 | L2Assoc. Read-only. Reset: Fixed,6. L2 cache associativity. |
| 7:0 | L2LineSize. Read-only. Reset: Fixed,64. L2 cache line size in bytes. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.14.1 "CPUID Instruction Functions", `CPUID_Fn80000006_ECX [L2 Cache Identifiers]`, PDF page 117. The value table of this field reads "0400h 1 MB" and "6h 8 – 15 ways".

| Bits | Verbatim text |
|---|---|
| 31:0 | CacheNumSets: cache number of sets. Read-only. Reset: Fixed,0000_07FFh. See Core::X86::Cpuid::CachePropEcx0[CacheNumSets]. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.14.1 "CPUID Instruction Functions", `CPUID_Fn8000001D_ECX_x02 [Cache Properties (L2)]`, PDF page 128.

| Bits | Verbatim text |
|---|---|
| 1 | CacheInclusive: cache inclusive. Read-only. Reset: Fixed,1. See Core::X86::Cpuid::CachePropEdx0[CacheInclusive]. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.14.1 "CPUID Instruction Functions", `CPUID_Fn8000001D_EDX_x02 [Cache Properties (L2)]`, PDF page 130.

- 07FFh plus 1 gives 2048 sets. 2048 sets times 8 ways times 64 bytes is 1,048,576 bytes.
- The meaning of the bit is given at the data cache entry: "0=Cache is not inclusive of lower cache levels. 1=Cache is inclusive of lower cache levels."

### E.7 The CPUID fields give 16 ways for the L3, and the register reference does not fix the L3 size

| Bits | Verbatim text |
|---|---|
| 31:18 | L3Size: L3 cache size. Read-only. Reset: XXXXh. The L3 cache size in 512 KB units. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.14.1 "CPUID Instruction Functions", `CPUID_Fn80000006_EDX [L3 Cache Identifiers]`, PDF page 118.

| Bits | Verbatim text |
|---|---|
| 31:22 | CacheNumWays: cache number of ways. Read-only. Reset: Fixed,00Fh. See Core::X86::Cpuid::CachePropEbx0[CacheNumWays]. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.14.1 "CPUID Instruction Functions", `CPUID_Fn8000001D_EBX_x03 [Cache Properties (L3)]`, PDF page 127.

> • NOTE: Core::X86::Cpuid::L3CacheId (CPUID_Fn80000006_EDX) register should be examined to determine the L3 size on a given product.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 1.8.1 "Features", PDF page 33.

- 00Fh plus 1 gives 16 ways.
- "XXXXh" means that the value depends on the product. The L3 size of the EPYC 9654 is not in the register reference. `lscpu` or CPUID on the machine gives it.

### E.8 Names of the data sources of an L1 fill

The register reference names where the data of an L1 fill came from. The names are the bits of event PMCx043 [G.6]. The reference also gives ready event codes:

> Demand L1 Data Cache Fills from local L2 Event[0x430143]
>
> Demand L1 Data Cache Fills from local L3 or different L2 in same CCX Event[0x430243]
>
> Demand L1 Data Cache Fills from another CCX cache in the same NUMA node Event[0x430443]
>
> Demand L1 Data Cache Fills from DRAM or MMIO in the same NUMA node Event[0x430843]

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.2 "Performance Measurement", Table 28 "Guidance for Common Performance Statistics with Complex Event Selects", PDF page 273. Same text in PPR-B2 volume 1, PDF page 275.

The source "L3" and the source "different L2 in the same CCX" share one bit of event PMCx043 [G.6]. This event cannot tell them apart.

## F. The register that enables or disables the prefetchers

### F.1 MSR C000_0108 "Prefetch Control": address, name, reset value

> `MSRC000_0108 [Prefetch Control] (Core::X86::Msr::PrefetchControl)`
>
> Reset: 0000_0000_0000_0000h.
>
> `_ccd[11:0]_lthree0_core[7:0]; MSRC000_0108`

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.15.2 "MSRs – MSRC000_xxxx", PDF page 208. Same text in PPR-B2 volume 1 (rev 0.47), PDF page 209.

### F.2 All bits of MSR C000_0108

- The text of each named bit starts with the word "Disable". The reference does not spell out "1 = disabled".
- Each named bit has the reset value 0.
- Bit 4 and bits 63:6 are reserved. Their meaning is not stated.

| Bits | Verbatim text |
|---|---|
| 63:6 | Reserved. |
| 5 | UpDown. Read-write. Reset: 0. Disable prefetcher that uses memory access history to determine whether to fetch the next or previous line into L2 cache for all memory accesses. |
| 4 | Reserved. |
| 3 | L2Stream. Read-write. Reset: 0. Disable prefetcher that uses history of memory access patterns to fetch additional sequential lines into L2 cache. |
| 2 | L1Region. Read-write. Reset: 0. Disable prefetcher that uses memory access history to fetch additional lines into L1 cache when the data access for a given instruction tends to be followed by a consistent pattern of other accesses within a localized region. |
| 1 | L1Stride. Read-write. Reset: 0. Disable stride prefetcher that uses memory access history of individual instructions to fetch additional lines into L1 cache when each access is a constant distance from the previous. |
| 0 | L1Stream. Read-write. Reset: 0. Disable stream prefetcher that uses history of memory access patterns to fetch additional sequential lines into L1 cache. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.15.2 "MSRs – MSRC000_xxxx", register MSRC000_0108, PDF page 208. Same text in PPR-B2 volume 1 (rev 0.47), PDF page 209.

### F.3 The register exists once per core, and both threads of a core share it

The instance line of F.1 has the parameters `_ccd`, `_lthree` and `_core`. It has no `_thread` parameter. Neighbouring registers such as MSRC000_0104 have the line `_ccd[11:0]_lthree0_core[7:0]_thread[1:0]`. The register reference explains the notation twice.

> The MSR parameters {lthree,core,thread} are implied by the identity of the core on which the RDMSR/WRMSR is being executed, and therefore are not represented in the physical mnemonic.
>
> MSRs that are:
>
> • per-thread have the {lthree,core,thread} parameters.
>
> • per-core do not have the thread parameter.
>
> • per-L3 do not have the {core,thread} parameters.
>
> • common to all L3's do not have the {lthree,core,thread} parameters.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 1.4.4.5.3 "MSR Access Method", PDF page 23. Same text in PPR-B2 volume 1, PDF page 22.

> Instances of core registers are designated as `ccd[n:0]_lthree[n:0]_core[n:0]_thread[1:0]`. Core registers may be shared at various levels of hierarchy as one register instance per node, per L3 complex, per core or per thread. The absence of the instance parameter `_thread[1:0]` signifies that there is not a specific instance of said register per thread and thus the register is shared between thread[1] and thread[0]. [...] Software must coordinate writing to shared registers with other threads in the same sharing hierarchy level.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.11 "Register Sharing", PDF pages 64-65. Same text in PPR-B2 volume 1, PDF page 65.

### F.4 Rules for reserved bits, and the meaning of "Reset"

A write to MSR C000_0108 must keep bit 4 and bits 63:6 as they were read.

> When a register field name is Reserved, and it does not explicitly specify an access type, then the implied access type is "write-as-read".
>
> • Reads must not depend on the read value.
>
> • Writes must only write the value that was read.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 1.4.4.9 "Field Name is Reserved", PDF page 27.

The reset value is the value before firmware runs. The register reference does not say what the BIOS of a given machine writes later.

> The Reset keyword is optional and specifies the value for a register field at the time that hardware exits reset, before firmware initialization initiates.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 1.4.4.11 "Field Reset", PDF page 28.

### F.5 CPUID reports whether the register exists

| Bits | Verbatim text |
|---|---|
| 13 | PrefetchCtlMsr. Read-only. Reset: 1. 1=Prefetch control MSR supported. See Core::X86::Msr::PrefetchControl. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.14.1 "CPUID Instruction Functions", `CPUID_Fn80000021_EAX [Extended Feature 2 EAX]`, PDF page 136. Same text in PPR-B2 volume 1, PDF page 137.

The guide limits the register to "some server variants of the AMD Zen4 microarchitecture" [A.7].

### F.6 The architecture manual lists the register without its bits (not specific to Zen 4)

> C000_0108h PrefetchControl — Controls enabling / disabling hardware prefetchers. See the appropriate BIOS and Kernel Developer’s Guide or Processor Programming Reference Manual for details.

Source: [APM2] 24593 rev 3.46, Appendix A "MSR Cross-Reference", Table A-1 "MSRs of the AMD64 Architecture", PDF page 824 (printed page 761).

### F.7 MSR C001_1020, C001_1022 and C001_102B are not in the register reference

- A search of all six volumes of PPR-B1 and of PPR-B2 for "C001_1020", "C001_1022" and "C001_102B" finds nothing.
- A search for the names "DC_CFG", "LS_CFG" and "CU_CFG" finds nothing.
- The list of registers in section 2.1.15.4 "MSRs - MSRC001_1xxx" goes from MSRC001_1005 to MSRC001_1019, from MSRC001_101B to MSRC001_1027, and from MSRC001_1027 to MSRC001_1030.
- So the public register reference documents one prefetch control register for this CPU: MSR C000_0108.

## G. Definitions of the core performance events

All texts of this section come from PPR-B1 volume 1 (55901 rev 0.53). PPR-B2 volume 1 (rev 0.47) gives the same definitions. A script compared the two texts. It found other section numbers, other page numbers, one changed cross reference [G.1] and the differences of item G.22.

| Events | Section in PPR-B1 (rev 0.53) | Section in PPR-B2 (rev 0.47) |
|---|---|---|
| PMCx003 | 2.1.16.4.1 "Floating-Point (FP) Events" | 2.1.16.5.1 |
| PMCx024 to PMCx05A | 2.1.16.4.2 "Load/Store (LS) Events" | 2.1.16.5.2 |
| PMCx0AE, PMCx0AF | 2.1.16.4.4 "DE Events" | 2.1.16.5.4 |
| PMCx0D6 | 2.1.16.4.5 "EX (SC) Events" | 2.1.16.5.5 |
| PMCx060 to PMCx072 | 2.1.16.4.6 "L2 Cache Events" | 2.1.16.5.6 |

### G.0 General rules of the event section

- Each thread has six core counters.
- An event is chosen by an event select and a unit mask.
- The reference states that some unit mask fields are not disclosed.
- A "speculative event" also counts occurrences during speculative execution.

> There are six core performance event counters per thread, six performance events counters per L3 complex and sixteen Data Fabric performance events counters mapped to the RDPMC instruction as follows:

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.1 "RDPMC Assignments", PDF page 272.

> • The term Event is the full value written to Core::X86::Msr::PERF_CTL0..5.
>
> • Core PMC select bits [63:36,31:16] are at the user's discretion, (i.e., they are not part of the event selection).
>
> Some UnitMask fields are not disclosed, but may be used by 2.1.16.2 [Performance Measurement].

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.2 "Performance Measurement", PDF page 272.

> Speculative event A performance monitor event counter that counts all occurrences of the event even if the event occurs during speculative code execution.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 1.5 "Definitions", PDF page 48.

The event select register has these fields. In an event code such as `Event[0x430143]` bits 7:0 (43h) are the event select and bits 15:8 (01h) are the unit mask.

| Bits | Verbatim text |
|---|---|
| 35:32 | EventSelect[11:8]. Read-write. Reset: 0h. Performance event select[11:8]. |
| 15:8 | UnitMask: event qualification. Read-write. Reset: 00h. Each UnitMask bit further specifies or qualifies the event specified by EventSelect. All events selected by UnitMask are simultaneously monitored. Unless otherwise stated, the UnitMask values shown may be combined (logically ORed) to select any desired combination of the sub-events for a given event. In some cases, certain combinations can result in misleading counts, or the UnitMask value is an ordinal rather than a bit mask. These situations are described where applicable, or should be obvious from the event descriptions. For events where no UnitMask table is shown, the UnitMask is Unused. |
| 7:0 | EventSelect[7:0]: event select. Read-write. Reset: 00h. EventSelect[11:0] = {EventSelect[11:8], EventSelect[7:0]}. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.15.3 "MSRs - MSRC001_0xxx", `MSRC001_0200 [Performance Event Select 0] (Core::X86::Msr::PERF_CTL0)`, PDF pages 237-238.

The sentence on "an ordinal rather than a bit mask" matters for PMCx041 [G.5] and for PMCx070 to PMCx072 [G.13 to G.15]. Those events list values of the whole field, not single bits.

### G.1 PMCx003: Retired SSE/AVX FLOPs

- The event counts floating-point operations at retirement.
- It needs a pair of counters, because it can count up to 64 per cycle.
- Bit 4 counts the multiply-accumulate operations on bfloat data. Each one counts as 2.

> `PMCx003 [Retired SSE/AVX FLOPs] (Core::X86::Pmc::Core::FpRetSseAvxOps)`
>
> Read-write. Reset: 00h.
>
> This is a retire-based event. The number of retired SSE/AVX FLOPs. The number of events logged per cycle can vary from 0 to 64. This event requires the use of the MergeEvent since it can count above 15 events per cycle. See 2.1.16.3 [Large Increment per Cycle Events]. It does not provide a useful count without the use of the MergeEvent.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.1 "Floating-Point (FP) Events", PDF page 278. Same text in PPR-B2 volume 1, PDF page 281 (there the cross reference reads "See 2.1.16.4").

| Bits | Verbatim text |
|---|---|
| 7:5 | Reserved. |
| 4 | BfloatMacFLOPs: bfloat Multiply-Accumulate FLOPs. Read-write. Reset: 0. Each bfloat MAC operation is counted as 2 FLOPS. |
| 3 | MacFLOPs: Multiply-Accumulate FLOPs. Read-write. Reset: 0. Each MAC operation is counted as 2 FLOPS. This event does not include bfloat MAC operations. |
| 2 | DivFLOPs: Divide/square root FLOPs. Read-write. Reset: 0. |
| 1 | MultFLOPs: Multiply FLOPs. Read-write. Reset: 0. |
| 0 | AddSubFLOPs: Add/subtract FLOPs. Read-write. Reset: 0. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.1 "Floating-Point (FP) Events", event PMCx003, PDF page 278.

How to pair two counters for this event:

> An option is provided for merging a pair of even/odd performance monitors to acquire an accurate count. First the odd numbered Core::X86::Msr::PERF_CTL0..5 is programmed with the event Core::X86::Pmc::Core::Merge (PMCxFFF) with the enable bit (En) turned on and with the remaining bits off. Then the corresponding even numbered Core::X86::Msr::PERF_CTL0..5 is programmed with the desired PMC event.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.3 "Large Increment per Cycle Events", PDF page 277.

### G.2 PMCx024: Bad Status 2

The event has one documented bit. It counts store-to-load conflicts [C.4].

> `PMCx024 [Bad Status 2] (Core::X86::Pmc::Core::LsBadStatus2)`
>
> Read-write. Reset: 00h.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", PDF page 284. Same text in PPR-B2 volume 1, PDF page 286.

| Bits | Verbatim text |
|---|---|
| 7:2 | Reserved. |
| 1 | StliOther. Read-write. Reset: 0. Store-to-load conflicts: A load was unable to complete due to a non-forwardable conflict with an older store. Most commonly, a load's address range partially but not completely overlaps with an uncompleted older store. Software can avoid this problem by using same-size and same-alignment loads and stores when accessing the same data. Vector/SIMD code is particularly susceptible to this problem; software should construct wide vector stores by manipulating vector elements in registers using shuffle/blend/swap instructions prior to storing to memory, instead of using narrow element-by-element stores. |
| 0 | Reserved. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", event PMCx024, PDF page 284.

### G.3 PMCx029: LS Dispatch

> `PMCx029 [LS Dispatch] (Core::X86::Pmc::Core::LsDispatch)`
>
> Read-write. Reset: 00h.
>
> Counts the number of operations dispatched to the LS unit. Unit Masks events are ADDed.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", PDF page 285. Same text in PPR-B2 volume 1, PDF page 287.

| Bits | Verbatim text |
|---|---|
| 7:3 | Reserved. |
| 2 | LdStDispatch: Load-op-Store Dispatch. Read-write. Reset: 0. Dispatch of an op that performs a load from and store to the same memory address. |
| 1 | StoreDispatch. Read-write. Reset: 0. Dispatch of an op that performs a memory store. |
| 0 | LdDispatch. Read-write. Reset: 0. Dispatch of an op that performs a memory load. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", event PMCx029, PDF page 285.

The reference uses this event with unit mask 07h as the count of all data cache accesses:

> All Data Cache Accesses Event[0x430729]

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.2 "Performance Measurement", Table 28, PDF page 273.

### G.4 PMCx035: Store to Load Forward

The event has no unit mask bits.

> `PMCx035 [Store to Load Forward] (Core::X86::Pmc::Core::LsSTLF)`
>
> Number of STLF hits.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", PDF page 285. Same text in PPR-B2 volume 1, PDF page 287.

| Bits | Verbatim text |
|---|---|
| 7:0 | Reserved. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", event PMCx035, PDF page 285.

### G.5 PMCx041: LS MAB Allocates by Type

The unit mask is not a set of single bits. The reference documents three values of the 7-bit field.

> `PMCx041 [LS MAB Allocates by Type] (Core::X86::Pmc::Core::LsMabAlloc)`
>
> Read-write. Reset: 00h.
>
> Counts when a LS pipe allocates a MAB entry.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", PDF page 286. Same text in PPR-B2 volume 1, PDF page 288.

| Bits | Verbatim text |
|---|---|
| 7 | Reserved. |
| 6:0 | LsMabAllocation. Read-write. Reset: 00h. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", event PMCx041, PDF page 286.

| Value | Verbatim text |
|---|---|
| 3Eh-00h | Reserved. |
| 3Fh | Load Store Allocations. |
| 40h | Hardware Prefetcher Allocations. |
| 7Eh-41h | Reserved. |
| 7Fh | All Allocations. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", event PMCx041, valid values of bits 6:0, PDF page 286.

### G.6 PMCx043: Demand Data Cache Fills by Data Source

> `PMCx043 [Demand Data Cache Fills by Data Source] (Core::X86::Pmc::Core::LsDmndFillsFromSys)`
>
> Read-write. Reset: 00h.
>
> Demand Data Cache Fills by Data Source.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", PDF page 286. Same text in PPR-B2 volume 1, PDF page 288.

| Bits | Verbatim text |
|---|---|
| 7 | AlternateMemories_NearFar. Read-write. Reset: 0. Requests that return from Extension Memory. |
| 6 | DramIO_Far. Read-write. Reset: 0. Requests that target another NUMA node and return from DRAM or MMIO. |
| 5 | Reserved. |
| 4 | NearFarCache_Far. Read-write. Reset: 0. Requests that target another NUMA node and return from another CCX's cache. |
| 3 | DramIO_Near. Read-write. Reset: 0. Requests that target the same NUMA node and return from DRAM or MMIO. |
| 2 | NearFarCache_Near. Read-write. Reset: 0. Requests that target the same NUMA node and return from another CCX's cache. |
| 1 | LocalCcx. Read-write. Reset: 0. Data returned from L3 or different L2 in the same CCX. |
| 0 | LocalL2. Read-write. Reset: 0. Data returned from local L2. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", event PMCx043, PDF page 286.

The word "demand" is not defined in the reference. The reference has separate events for fills by software prefetch (PMCx059) and by hardware prefetch (PMCx05A, item G.9).

### G.7 PMCx045: L1 DTLB Misses

The event has no description sentence. Its bits split the reloads of the L1 data TLB by page size and by hit or miss in the L2 TLB.

> `PMCx045 [L1 DTLB Misses] (Core::X86::Pmc::Core::LsL1DTlbMiss)`
>
> Read-write. Reset: 00h.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", PDF page 287. Same text in PPR-B2 volume 1, PDF page 289.

| Bits | Verbatim text |
|---|---|
| 7 | TlbReload1GL2Miss. Read-write. Reset: 0. DTLB reload to a 1-G page that also missed in the L2 TLB. |
| 6 | TlbReload2ML2Miss. Read-write. Reset: 0. DTLB reload to a 2-M page that also missed in the L2 TLB. |
| 5 | TlbReloadCoalescedPageMiss. Read-write. Reset: 0. DTLB reload to a coalesced page that also missed in the L2 TLB. |
| 4 | TlbReload4KL2Miss. Read-write. Reset: 0. DTLB reload to a 4-K page that missed the L2 TLB. |
| 3 | TlbReload1GL2Hit. Read-write. Reset: 0. DTLB reload to a 1-G page that hit in the L2 TLB. |
| 2 | TlbReload2ML2Hit. Read-write. Reset: 0. DTLB reload to a 2-M page that hit in the L2 TLB. |
| 1 | TlbReloadCoalescedPageHit. Read-write. Reset: 0. DTLB reload to a coalesced page that hit in the L2 TLB. |
| 0 | TlbReload4KL2Hit. Read-write. Reset: 0. DTLB reload to a 4-K page that hit in the L2 TLB. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", event PMCx045, PDF page 287.

Bit 3 speaks of a 1-G page that "hit in the L2 TLB". The guide says "1-Gbyte pages are only cached in the L1 DTLB" [A.13]. The texts do not explain how these two statements fit together.

### G.8 PMCx047: Misaligned loads

The event counts loads only. No event for misaligned stores was found in the reference.

> `PMCx047 [Misaligned loads] (Core::X86::Pmc::Core::LsMisalLoads)`
>
> Read-write. Reset: 00h.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", PDF page 287. Same text in PPR-B2 volume 1, PDF page 289.

| Bits | Verbatim text |
|---|---|
| 7:2 | Reserved. |
| 1 | MA4K. Read-write. Reset: 0. The number of 4-KB misaligned (i.e., page crossing) loads. |
| 0 | MA64. Read-write. Reset: 0. The number of 64-B misaligned (i.e., cacheline crossing) loads. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", event PMCx047, PDF page 287.

### G.9 PMCx05A: Hardware Prefetch Data Cache Fills

The bits have the same names and the same texts as the bits of PMCx043.

> `PMCx05A [Hardware Prefetch Data Cache Fills] (Core::X86::Pmc::Core::LsHwPfDcFills)`
>
> Read-write. Reset: 00h.
>
> Hardware Prefetch Data Cache Fills by Data Source.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", PDF page 288. Same text in PPR-B2 volume 1, PDF page 290.

| Bits | Verbatim text |
|---|---|
| 7 | AlternateMemories_NearFar. Read-write. Reset: 0. Requests that return from Extension Memory. |
| 6 | DramIO_Far. Read-write. Reset: 0. Requests that target another NUMA node and return from DRAM or MMIO. |
| 5 | Reserved. |
| 4 | NearFarCache_Far. Read-write. Reset: 0. Requests that target another NUMA node and return from another CCX's cache. |
| 3 | DramIO_Near. Read-write. Reset: 0. Requests that target the same NUMA node and return from DRAM or MMIO. |
| 2 | NearFarCache_Near. Read-write. Reset: 0. Requests that target the same NUMA node and return from another CCX's cache. |
| 1 | LocalCcx. Read-write. Reset: 0. Data returned from L3 or different L2 in the same CCX. |
| 0 | LocalL2. Read-write. Reset: 0. Data returned from local L2. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", event PMCx05A, PDF page 288.

The reference does not say which prefetchers this event covers. The event is in the load-store group, and its name says "Data Cache Fills".

### G.10 PMCx060: Requests to L2 Group1

> `PMCx060 [Requests to L2 Group1] (Core::X86::Pmc::L2::L2RequestG1)`
>
> Read-write.
>
> All L2 Cache Requests (Breakdown 1 - Common)

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", PDF page 298. Same text in PPR-B2 volume 1, PDF page 300.

| Bits | Verbatim text |
|---|---|
| 7 | RdBlkL. Read-write. Data Cache Reads (including hardware and software prefetch). |
| 6 | RdBlkX. Read-write. Data Cache Stores |
| 5 | LsRdBlkC_S. Read-write. Data Cache Shared Reads |
| 4 | CacheableIcRead. Read-write. Instruction Cache Reads. |
| 3 | ChangeToX: Data Cache State Change Requests. Read-write. Request change to writable, check L2 for current state. |
| 2 | PrefetchL2Cmd. Read-write. |
| 1 | L2HwPf: L2 Prefetcher. Read-write. All prefetches accepted by L2 pipeline, hit or miss. Types of PF and L2 hit/miss broken out in a separate perfmon event |
| 0 | Group2. Read-write. MiscRequests. Read-write. Various Noncacheable requests. Non-cached Data Reads, Non-cached Instruction Reads, Self-modifying code checks. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", event PMCx060, PDF page 298.

Bit 2 (PrefetchL2Cmd) has a name and no text. The reference builds these counts from the event:

> All L2 Cache Accesses Event[0x43F960] + Event[0x431F70] + Event[0x431F71] + Event[0x431F72]
>
> L2 Cache Access from L1 Data Cache Miss (including Prefetch) Event[0x43E860]
>
> L2 Cache Access from L2 Cache HWPF Event[0x431F70] + Event[0x431F71] + Event[0x431F72]

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.2 "Performance Measurement", Table 28, PDF page 273.

### G.11 PMCx064: Core to L2 Cacheable Request Access Status

The event does not count L2 prefetches.

> `PMCx064 [Core to L2 Cacheable Request Access Status] (Core::X86::Pmc::L2::L2CacheReqStat)`
>
> Read-write.
>
> L2 Cache Request Outcomes (not including L2 Prefetch).

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", PDF page 298. Same text in PPR-B2 volume 1, PDF page 301.

| Bits | Verbatim text |
|---|---|
| 7 | LsRdBlkCS: Data Cache Shared Read Hit in L2. Read-write. LsRdBlkCS |
| 6 | LsRdBlkLHitX: Data Cache Read Hit in L2. Read-write. Modifiable |
| 5 | LsRdBlkLHitS: Data Cache Read Hit Non-Modifiable Line in L2. Read-write. |
| 4 | LsRdBlkX: Data Cache Store or State Change Hit in L2. Read-write. |
| 3 | LsRdBlkC: Data Cache Req Miss in L2. Read-write. |
| 2 | IcFillHitX: Instruction Cache Hit Modifiable Line in L2. Read-write. IcFillHitX |
| 1 | IcFillHitS: Instruction Cache Hit Non-Modifiable Line in L2.. Read-write. |
| 0 | IcFillMiss: Instruction Cache Req Miss in L2. Read-write. IcFillMiss |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", event PMCx064, PDF page 298.

The reference builds these counts from the event:

> L2 Cache Miss from L1 Data Cache Miss Event[0x430864]
>
> L2 Cache Hit from L1 Data Cache Miss Event[0x43F064]

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.2 "Performance Measurement", Table 28, PDF page 273.

### G.12 The three L2 prefetch events share one layout

- PMCx070 counts prefetches that hit in the L2.
- PMCx071 counts prefetches that miss the L2 and hit the L3.
- PMCx072 counts prefetches that miss the L2 and the L3.
- Each event documents three values of the 8-bit unit mask: 1Fh, E0h and FFh.
- The reference does not name the single bits. The value 1Fh has five bits set. The value E0h has three bits set.

### G.13 PMCx070: L2 Prefetch Hit in L2

> `PMCx070 [L2 Prefetch Hit in L2] (Core::X86::Pmc::L2::L2PfHitL2)`
>
> Read-write.
>
> Counts all L2 prefetches accepted by L2 pipeline which hit in the L2 cache.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", PDF page 299. Same text in PPR-B2 volume 1, PDF page 301.

| Bits | Verbatim text |
|---|---|
| 7:0 | Prefetches. Read-write. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", event PMCx070, PDF page 299.

| Value | Verbatim text |
|---|---|
| 1Eh-00h | Reserved. |
| 1Fh | Counts requests generated from L2 Hardware Prefetchers. |
| DFh-20h | Reserved. |
| E0h | Counts requests generated from L1 DC Hardware Prefetchers. |
| FEh-E1h | Reserved. |
| FFh | Counts requests generated from L1 DC and L2 Hardware Prefetchers. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", event PMCx070, valid values of bits 7:0, PDF page 299.

### G.14 PMCx071: L2 Prefetcher Hits in L3

The field text ends with the lone word "L2Stream". The reference does not explain it.

> `PMCx071 [L2 Prefetcher Hits in L3] (Core::X86::Pmc::L2::L2PfMissL2HitL3)`
>
> Read-write.
>
> Counts all L2 prefetches accepted by the L2 pipeline which miss the L2 cache and hit the L3.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", PDF page 299. Same text in PPR-B2 volume 1, PDF page 301.

| Bits | Verbatim text |
|---|---|
| 7:0 | Prefetches. Read-write. L2Stream |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", event PMCx071, PDF page 299.

| Value | Verbatim text |
|---|---|
| 1Eh-00h | Reserved. |
| 1Fh | Counts requests generated from L2 Hardware Prefetchers. |
| DFh-20h | Reserved. |
| E0h | Counts requests generated from L1 DC Hardware Prefetchers. |
| FEh-E1h | Reserved. |
| FFh | Counts requests generated from L1 DC and L2 Hardware Prefetchers. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", event PMCx071, valid values of bits 7:0, PDF page 299.

### G.15 PMCx072: L2 Prefetcher Misses in L3

> `PMCx072 [L2 Prefetcher Misses in L3] (Core::X86::Pmc::L2::L2PfMissL2L3)`
>
> Read-write.
>
> Counts all L2 prefetches accepted by the L2 pipeline which miss the L2 and the L3 caches

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", PDF page 300. Same text in PPR-B2 volume 1, PDF page 302.

| Bits | Verbatim text |
|---|---|
| 7:0 | Prefetches. Read-write. L2Stream |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", event PMCx072, PDF page 300.

| Value | Verbatim text |
|---|---|
| 1Eh-00h | Reserved. |
| 1Fh | Counts requests generated from L2 Hardware Prefetchers. |
| DFh-20h | Reserved. |
| E0h | Counts requests generated from L1 DC Hardware Prefetchers. |
| FEh-E1h | Reserved. |
| FFh | Counts requests generated from L1 DC and L2 Hardware Prefetchers. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.6 "L2 Cache Events", event PMCx072, valid values of bits 7:0, PDF page 300.

The reference builds these counts from the three events, all with unit mask 1Fh:

> L2 Cache Miss from L2 Cache HWPF Event[0x431F71] + Event[0x431F72]
>
> L2 Cache Hit from L2 Cache HWPF Event[0x431F70]

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.2 "Performance Measurement", Table 28, PDF page 273.

### G.16 PMCx0AE: Dispatch Resource Stall Cycles 1

Bit 2 counts stall cycles for a full store queue. Bit 1 counts stall cycles for a full load queue.

> `PMCx0AE [Dispatch Resource Stall Cycles 1] (Core::X86::Pmc::Core::DeDisDispatchTokenStalls1)`
>
> Read-write. Reset: 00h.
>
> Cycles where a dispatch group is valid but does not get dispatched due to a Token Stall. UnitMask bits select the stall types included in the count.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.4 "DE Events", PDF page 293. Same text in PPR-B2 volume 1, PDF page 295.

| Bits | Verbatim text |
|---|---|
| 7 | FpFlushRecoveryStall. Read-write. Reset: 0. Counts FP Flush Recovery stall cycles. |
| 6 | FPSchRsrcStall: FP scheduler resource stall. Read-write. Reset: 0. Counts FP Scheduler token stall cycles. |
| 5 | FpRegFileRsrcStall: floating-point register file resource stall. Read-write. Reset: 0. Counts FP Register File token stall cycles. This applies to all ops that have an FP or SIMD destination register. |
| 4 | TakenBrnchBufferRsrc: taken branch buffer resource stall. Read-write. Reset: 0. Counts Taken Branch Buffer token stall cycles. |
| 3 | Reserved. |
| 2 | StoreQueueRsrcStall: Store Queue resource stall. Read-write. Reset: 0. Counts Store Queue token stall cycles. |
| 1 | LoadQueueRsrcStall: Load Queue resource stall. Read-write. Reset: 0. Counts Load Queue token stall cycles. |
| 0 | IntPhyRegFileRsrcStall: Integer Physical Register File resource stall. Read-write. Reset: 0. Counts Integer PRF token stall cycles. This applies to all ops that have an integer destination register. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.4 "DE Events", event PMCx0AE, PDF page 293.

The word "token" is not defined in the reference.

### G.17 PMCx0AF: Dynamic Tokens Dispatch Stall Cycles 2

> `PMCx0AF [Dynamic Tokens Dispatch Stall Cycles 2] (Core::X86::Pmc::Core::DeDisDispatchTokenStalls2)`
>
> Read-write. Reset: 00h.
>
> Cycles where a dispatch group is valid but does not get dispatched due to a token stall. UnitMask bits select the stall types included in the count.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.4 "DE Events", PDF page 293. Same text in PPR-B2 volume 1, PDF page 295.

| Bits | Verbatim text |
|---|---|
| 7:6 | Reserved. |
| 5 | RetireTokenStall. Read-write. Reset: 0. Counts Retire Queue token stall cycles. |
| 4 | Reserved. |
| 3 | IntSch3TokenStall. Read-write. Reset: 0. Counts Integer Scheduler Queue 3 token stall cycles. |
| 2 | IntSch2TokenStall. Read-write. Reset: 0. Counts Integer Scheduler Queue 2 token stall cycles. |
| 1 | IntSch1TokenStall. Read-write. Reset: 0. Counts Integer Scheduler Queue 1 token stall cycles. |
| 0 | IntSch0TokenStall. Read-write. Reset: 0. Counts Integer Scheduler Queue 0 token stall cycles. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.4 "DE Events", event PMCx0AF, PDF page 293.

### G.18 PMCx0D6: Cycles With No Retire

- Bits 4:0 give the reason why no op retired in a cycle. Only the lowest-numbered reason is counted per cycle.
- Bits 7:5 are a filter for bit 1. The value 5h makes bit 1 count only cycles where a load has not completed.

> `PMCx0D6 [Cycles With No Retire] (Core::X86::Pmc::Core::ExNoRetire)`
>
> Read-write. Reset: 00h.
>
> This event counts cycles when the hardware thread does not retire any ops for reasons selected by UnitMask[4:0]. UnitMask events [4:0] are mutually exclusive. If multiple reasons apply for a given cycle, the lowest numbered UnitMask event is counted.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.5 "EX (SC) Events", PDF page 296. Same text in PPR-B2 volume 1, PDF page 298.

| Bits | Verbatim text |
|---|---|
| 7:5 | CompletionFilter. Read-write. Reset: 0h. |
| 4 | ThreadNotSelected. Read-write. Reset: 0. The number cycles where ops could have retired (i.e. did not fall into UnitMask events [0]...[3]). but did not retire because thread arbitration did not select the thread for retire. |
| 3 | Other. Read-write. Reset: 0. The number of cycles where ops could have retired (self and older ops are complete), but were stopped from retirement for other reasons: retire breaks, traps, faults, etc. |
| 2 | Reserved. |
| 1 | NotComplete. Read-write. Reset: 0. The number of cycles where the oldest retire slot did not have its completion bits set. |
| 0 | Empty. Read-write. Reset: 0. The number of cycles when there were no valid ops in the retire queue. This may be caused by front-end bottlenecks or pipeline redirects. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.5 "EX (SC) Events", event PMCx0D6, PDF page 296.

| Value | Verbatim text |
|---|---|
| 0h | Load and ALU completion is considered for UnitMask[1]:NotComplete events. |
| 4h-1h | Reserved. |
| 5h | Only missing load completion is considered for UnitMask[1]:NotComplete events. |
| 7h-6h | Reserved. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.5 "EX (SC) Events", event PMCx0D6, valid values of bits 7:5, PDF page 296.

The reference uses the event to split stall time into a memory part and a rest. Unit mask A2h is filter 5h with bit 1. Unit mask 02h is filter 0h with bit 1.

> Backend Bound - Memory Fraction of dispatched slots that remained unused because of stalls due to the memory subsystem. Backend Bound * (Event[43A2D6] / Event[4302D6])

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.2 "Performance Measurement", Table 29 "Guidance for Pipeline Utilization Analysis Statistics", PDF page 277.

### G.19 Related event, not on the request list: PMCx044 "Any Data Cache Fills by Data Source"

- The event has the same eight bit names as PMCx043.
- Its description is "Any Data Cache Fills by Data Source."
- The text of bit 6 differs from PMCx043. It ends with "return from DRAM." and leaves out "or MMIO".

> `PMCx044 [Any Data Cache Fills by Data Source] (Core::X86::Pmc::Core::LsAnyFillsFromSys)`
>
> Any Data Cache Fills by Data Source.
>
> 6 DramIO_Far. Read-write. Reset: 0. Requests that target another NUMA node and return from DRAM.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.16.4.2 "Load/Store (LS) Events", PDF page 286.

### G.20 Related sampling register, not on the request list: IBS Op Data 2 (data source of a sampled load)

The lead in the task came from samples. If the samples are IBS samples, this register defines their data source field.

- The register is valid only for loads that miss the L1 data cache and the L2 cache.
- The value list has no value for the local L2.

> `MSRC001_1036 [IBS Op Data 2] (Core::X86::Msr::IBS_OP_DATA2)`
>
> Reset: 0000_0000_0000_0000h.
>
> Data is only valid for load operations that miss both the L1 data cache and the L2 cache.
>
> If a load operation crosses a 64B boundary, the data returned in this register may be for either one of the two cache lines that are accessed.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.15.4 "MSRs - MSRC001_1xxx", PDF page 269. Same text in PPR-B2 volume 1, PDF page 271.

| Value | Verbatim text |
|---|---|
| 0h | No valid status. |
| 1h | LocalCcx. Local L3 or different L2 in the same CCX. |
| 2h | NearFarCache_Near. Requests that target the same NUMA node and return from another CCX's cache. |
| 3h | DramIO_Near. Requests that target the same NUMA node and return from DRAM or MMIO. |
| 4h | Reserved. |
| 5h | NearFarCache_Far. Requests that target another NUMA node and return from another CCX's cache. |
| 6h | LongLat_NearFar. Long-latency DIMM. |
| 7h | DramIO_Far. Requests that target the same NUMA node and return from DRAM or MMIO. |
| 8h | Ext_NearFar. Extension Memory. |
| Ch | Peer_NearFar. Coherent Memory of a different processor type. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.15.4 "MSRs - MSRC001_1xxx", register MSRC001_1036, valid values of the field DataSrc, PDF page 269.

The text of value 7h in PPR-B1 repeats the text of value 3h. PPR-B2 corrects it [G.22].

### G.21 Related sampling register, not on the request list: IBS Op Data 3 (cache miss data of a sampled load or store)

> `MSRC001_1037 [IBS Op Data 3] (Core::X86::Msr::IBS_OP_DATA3)`
>
> Data in this register is only valid when either Core::X86::Msr::IBS_OP_DATA3[IbsStOp] or Core::X86::Msr::IBS_OP_DATA3[IbsLdOp] are set.

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.15.4 "MSRs - MSRC001_1xxx", PDF page 270. Same text in PPR-B2 volume 1, PDF page 272.

| Bits | Verbatim text |
|---|---|
| 47:32 | IbsDcMissLat: data cache miss latency. Read-write,Volatile. Reset: 0000h. Indicates the number of clock cycles from when a miss is detected in the data cache to when the data was delivered to the core. The value returned by this counter is not valid for data cache Writes or prefetch instructions. |
| 31:26 | IbsOpDcMissOpenMemReqs: outstanding memory requests on DC fill. Read-write,Volatile. Reset: 00h. The number of allocated, valid DC MABs when the MAB corresponding to a tagged DC miss op is deallocated. Includes the MAB allocated by the sampled op. 00000b=No information provided. |
| 21 | IbsSwPf: software prefetch. Read-write,Volatile. Reset: 0. 1=The op is a software prefetch. |
| 20 | IbsL2Miss: L2 cache miss for the sampled operation. Read-write,Volatile. Reset: 0. 1=The operation missed in the L2, regardless of whether the op initiated the request to the L2. This is not expected to be set for store operations to non-cacheable memory. |
| 19 | IbsDcL2TlbHit1G: data cache L2TLB hit in 1G page. Read-write,Volatile. Reset: 0. 1=The physical address for the tagged load or store operation was present in a 1G page table entry in the data cache L2TLB. |
| 16 | DcMissNoMabAlloc: DC miss with no MAB allocated. Read-write,Volatile. Reset: 0. 1=The tagged load or store operation hit on an already allocated MAB. |
| 8 | IbsDcMisAcc: misaligned access. Read-write,Volatile. Reset: 0. 1=The tagged load or store operation crosses a 64 byte address boundary. |
| 7 | IbsDcMiss: data cache miss. Read-write,Volatile. Reset: 0. 1=The cache line used by the tagged load or store was not present in the data cache. This is not expected to be set for store operations to non-cacheable memory. |
| 5 | IbsDcL1TlbHit1G: data cache L1TLB hit in 1G page. Read-write,Volatile. Reset: 0. 1=The physical address for the tagged load or store operation was present in a 1G page table entry in the data cache L1TLB. |

Source: [PPR-B1 vol 1] 55901 rev 0.53, section 2.1.15.4 "MSRs - MSRC001_1xxx", register MSRC001_1037, PDF pages 270-271.

An erratum of this CPU affects bit 8 for AVX-512 loads. It applies to stepping B1 and to stepping B2.

> When sampled by IBS (Instruction Based Sampling), AVX-512 loads always set Core::X86::Msr::IBS_OP_DATA3[IbsDcMisAcc] = 1 regardless of whether the memory access is misaligned or not.
>
> Software can use Core::X86::Msr::IBS_DC_LINADDR and IBS_OP_DATA3[IbsOpMemWidth] to determine if the memory access is 64B (i.e. cacheline) aligned.

Source: [RG] 57095 rev 1.05, erratum 1460 "IBS (Instruction Based Sampling) Sample Will Report Incorrect Misaligned Information for AVX-512 Loads", PDF page 58. Table 6 on PDF page 12 marks the erratum for Genoa-B1 and for Genoa-B2.

### G.22 Differences between PPR-B1 (rev 0.53) and PPR-B2 (rev 0.47) near the quoted items

A script compared the two texts for every section quoted in this file. It found these differences of content.

- IBS Op Data 2, value 7h. PPR-B2 reads:

> 7h DramIO_Far. Requests that target another NUMA node and return from DRAM or MMIO.

Source: [PPR-B2 vol 1] 55901 rev 0.47, section 2.1.15.4 "MSRs - MSRC001_1xxx", register MSRC001_1036, PDF page 271.

- IBS Op Data 3, field IbsDcMissLat. PPR-B2 reads:

> The value returned by this counter is not valid for non-load ops (Core::X86::Msr::IBS_OP_DATA3[IbsLdOp]=0) or software prefetch ops (Core::X86::Msr::IBS_OP_DATA3[IbsSwPf]=1).

Source: [PPR-B2 vol 1] 55901 rev 0.47, section 2.1.15.4 "MSRs - MSRC001_1xxx", register MSRC001_1037, PDF page 272.

- Table 28, the unit of one formula. PPR-B1 reads "Average L3 Cache Read Miss Latency (in core clocks)". PPR-B2 reads:

> Average L3 Cache Read Miss Latency (in nanoseconds)

Source: [PPR-B2 vol 1] 55901 rev 0.47, section 2.1.16.2 "Performance Measurement", Table 28, PDF page 275.

- PPR-B2 has a new section 2.1.16.3 "Pipeline Utilization Analysis". So the event sections are numbered 2.1.16.5.x in PPR-B2 and 2.1.16.4.x in PPR-B1.
- The event texts of G.1 to G.19 are equal in both revisions. Small differences of form exist: PPR-B1 prints "; PMC=0000_0000h" after the name of each L2 event, and PPR-B2 does not.

## H. Stack use, alignment, and data that crosses a cache line or a page

### H.1 A load or store that crosses a 64-byte boundary costs at least one cycle and halves the throughput

- The boundary for loads is 64 bytes.
- Stores have two boundaries: 64 bytes for the TLB and tag access, 32 bytes for writing the data.
- A misaligned load or store needs two cycles of data cache access in place of one.

> The data cache natural alignment boundary is 64 bytes for loads. A misaligned load operation suffers, at minimum, a one cycle penalty in the load-store pipeline if it spans a 64-byte boundary. Stores have two different alignment boundaries. The alignment boundary for accessing TLB and tags is 64 bytes, and the alignment boundary for writing data to the cache or memory system is 32 bytes. Throughput for misaligned loads and stores is half that of aligned loads and stores since a misaligned load or store requires two cycles to access the data cache (versus a single cycle for aligned loads and stores).

Source: [SOG4] 57647 rev 1.00, section 2.6.2 "L1 Data Cache", PDF pages 16-17.

### H.2 An operation that crosses a 4 Kbyte boundary can cost more, and the guide gives no number

> Operations that are misaligned across a 4Kbyte boundary will in some cases incur additional significant penalties.

Source: [SOG4] 57647 rev 1.00, section 2.6.2 "L1 Data Cache", PDF page 17.

This sentence is about one operation whose own bytes cross the boundary. The guide says nothing about data that starts shortly after a page boundary.

### H.3 The latency table adds one cycle for a misaligned operand and one cycle for a 512-bit load

> • Misaligned memory operands: add an additional cycle
>
> • 512-bit loads: add an additional cycle

Source: [SOG4] 57647 rev 1.00, Appendix A, section A.1 "Instruction Latency Assumptions", PDF page 48.

### H.4 Aligned data: the aligned and the unaligned instruction forms run equally fast

> For aligned memory accesses, the aligned and unaligned load and store instructions (for example, MOVUPS/MOVAPS) provide identical performance.
>
> Natural alignment for a 256-bit vector is 32 bytes and aligning them to a 32-byte boundary provides a performance advantage.

Source: [SOG4] 57647 rev 1.00, section 2.6.2 "L1 Data Cache", PDF page 17.

### H.5 A 512-bit load uses its load pipe for two cycles, and a 512-bit store runs as two 256-bit stores

The loop reads 256 bytes per pass. If it does so with 512-bit loads, these statements apply.

> • 512-bit load operations utilize their 256-bit load pipeline for two consecutive cycles (three if 32-byte misaligned).
>
> • Compared to 256-bit or smaller load operations, 512-bit load operations have one additional cycle of load-to-use latency.
>
> • 512-bit store operations execute as two 256-bit stores. The misalign boundary for each of these 256-bit stores is 32 bytes.

Source: [SOG4] 57647 rev 1.00, section 2.6.2.2 "512-Bit Load and Store Operations", PDF page 17.

### H.6 Stack: the Zen 4 guide has no section on stack alignment or on the placement of stack data

The only stack topic of the guide is "Stack Pointer Tracking". It is about the register rSP, not about the data on the stack.

> The integer rename unit provides a mechanism to optimize the execution of certain implicit operations on the stack pointer and certain references to the stack pointer. The term stack pointer refers to the rSP register. When the stack pointer is tracked supported instructions no longer have an execution dependency on older instructions which perform implicit updates of the stack pointer.

Source: [SOG4] 57647 rev 1.00, section 2.9.7 "Stack Pointer Tracking for Dependency Removal", PDF pages 29-30.

The guide lists memory references through rSP among the uses that profit from this tracking:

> • Memory references for load and store using rSP as base or index register.

Source: [SOG4] 57647 rev 1.00, section 2.9.7 "Stack Pointer Tracking for Dependency Removal", PDF page 30.

The list of key features has one more mention of the stack:

> 4-way x86 instruction decoding with sideband stack optimizer

Source: [SOG4] 57647 rev 1.00, section 2.1 "Key Microarchitecture Features", PDF page 12.

### H.7 The architecture manual gives three general rules on the stack and on alignment (not specific to Zen 4)

> Control-transfer performance can degrade significantly when the stack pointer is not aligned properly. Stack pointers should be word aligned in 16-bit segments, doubleword aligned in 32-bit segments, and quadword aligned in 64-bit mode.

Source: [APM1] 24592 rev 3.25, section 3.7.3.1 "Stack Alignment", PDF page 120 (printed page 82).

> Data alignment directly affects memory-access performance. Data alignment is particularly important when accessing streaming (also called non-temporal) data—data that will not be reused and therefore should not be cached. Data alignment is also important in cases where data that is written by one instruction is subsequently read by a subsequent instruction soon after the write.

Source: [APM1] 24592 rev 3.25, section 3.10.3 "Align Data", PDF page 145 (printed page 107).

> When allocating space on the stack for local variables and/or outgoing parameters within a procedure, adjust the stack pointer and use moves rather than pushes. This method of allocation allows random access to the outgoing parameters, so that they can be set up when they are calculated instead of being held in a register or memory until the procedure call. This method also reduces stack-pointer dependencies.

Source: [APM1] 24592 rev 3.25, section 3.10.9 "Optimize Stack Allocation", PDF page 146 (printed page 108).

### H.8 Reads and writes that share a page: no statement, apart from the forwarding rule

- No document makes a statement about a load and a store that lie in the same 4 KiB page.
- The forwarding rule of C.3 is the only statement that uses the offset inside a page (bits 11:0).
- The term "4K aliasing" does not occur in any of the documents.
- The words "false-store dependency" occur once, in the architecture manual. The sentence is about software prefetch instructions. Its example uses a cache-line size of 32 bytes. The line size of Zen 4 is 64 bytes [B.3].

> To prevent a false-store dependency from stalling a prefetch instruction, prefetched data should be located at least one cache-line away from the address of any surrounding data write. For example, if the cache-line size is 32 bytes, avoid prefetching from data addresses within 32 bytes of the data address in a preceding write instruction.

Source: [APM1] 24592 rev 3.25, section 3.9.6.1 "Cache Prefetching", PDF page 144 (printed page 106).

### H.9 Events and sample bits that report a crossing

- Event PMCx047 counts loads that cross a 64-byte boundary (bit 0) and loads that cross a 4 KB boundary (bit 1) [G.8].
- The sampling register IBS Op Data 3 has bit 8 for a load or store that crosses a 64-byte boundary [G.21].
- Erratum 1460 says that this bit is always 1 for AVX-512 loads [G.21].

## Secondary source, not vendor text: single-bit names for PMCx070, PMCx071 and PMCx072

This section is NOT taken from an AMD document. It is listed because the register reference does not name the single bits of these three events [G.12].

- Source: the Linux kernel source, file `tools/perf/pmu-events/arch/x86/amdzen4/cache.json`, release tag v6.12.
- Downloaded from `https://api.github.com/repos/torvalds/linux/contents/tools/perf/pmu-events/arch/x86/amdzen4/cache.json?ref=v6.12`.
- Local copy: `secondary-linux-perf/amdzen4-cache.json` below the base folder, sha256 `a039ef5e47f117e255c67a3b8cceea892f3189302ab85ec2f7db99605f7c7458`.
- The same folder holds `amdzen4-memory.json`, `amdzen4-recommended.json` and the commit list of cache.json. They come from the same kernel tree. They are not used in this file.
- The file entered the kernel with commit 658448281d19 of 2022-12-14. The author signs with an amd.com address.
- The commit message says: "Add core events taken from Section 2.1.15.4 "Core Performance Monitor Counters" in the Processor Programming Reference (PPR) for AMD Family 19h Model 11h Revision B1 processors."
- In PPR rev 0.53 the core events are in section 2.1.16.4, not in 2.1.15.4. So the Linux file was made from an earlier PPR revision. That revision was not obtained (see "Notes on availability").

The Linux file gives these unit masks for event 0x70. Events 0x71 and 0x72 use the same eight masks.

| Unit mask | Linux event name | Description in the Linux file |
|---|---|---|
| 0x01 | l2_pf_hit_l2.l2_stream | L2 prefetches accepted by the L2 pipeline which hit in the L2 cache of type L2Stream (fetch additional sequential lines into L2 cache). |
| 0x02 | l2_pf_hit_l2.l2_next_line | L2 prefetches accepted by the L2 pipeline which hit in the L2 cache of type L2NextLine (fetch the next line into L2 cache). |
| 0x04 | l2_pf_hit_l2.l2_up_down | L2 prefetches accepted by the L2 pipeline which hit in the L2 cache of type L2UpDown (fetch the next or previous line into L2 cache for all memory accesses). |
| 0x08 | l2_pf_hit_l2.l2_burst | L2 prefetches accepted by the L2 pipeline which hit in the L2 cache of type L2Burst (aggressively fetch additional sequential lines into L2 cache). |
| 0x10 | l2_pf_hit_l2.l2_stride | L2 prefetches accepted by the L2 pipeline which hit in the L2 cache of type L2Stride (fetch additional lines into L2 cache when each access is at a constant distance from the previous). |
| 0x20 | l2_pf_hit_l2.l1_stream | L2 prefetches accepted by the L2 pipeline which hit in the L2 cache of type L1Stream (fetch additional sequential lines into L1 cache). |
| 0x40 | l2_pf_hit_l2.l1_stride | L2 prefetches accepted by the L2 pipeline which hit in the L2 cache of type L1Stride (fetch additional lines into L1 cache when each access is a constant distance from the previous). |
| 0x80 | l2_pf_hit_l2.l1_region | L2 prefetches accepted by the L2 pipeline which hit in the L2 cache of type L1Region (fetch additional lines into L1 cache when the data access for a given instruction tends to be followed by a consistent pattern of other accesses within a localized region). |
| 0xff | l2_pf_hit_l2.all | L2 prefetches accepted by the L2 pipeline which hit in the L2 cache of all types. |

What can be said about this table, and what cannot:

- The five masks 0x01 to 0x10 add up to 1Fh. The three masks 0x20 to 0x80 add up to E0h. These sums equal the two group values of the register reference [G.13].
- The names L2NextLine, L2Burst and L2Stride do not occur in SOG4, PPR-B1 or PPR-B2.
- SOG4 and MSR C000_0108 name two L2 prefetchers (L2 Stream, L2 Up/Down). The Linux file names five.
- No vendor text read here confirms that the single bits count separately on this CPU. A run of the events on the machine can check it.

## Not stated in the vendor texts

"Not stated" means: no statement was found in SOG4, PPR-B1 or PPR-B2, and none in the other documents listed under "Sources". Each line was checked by a keyword search of the text files.

### A. Prefetchers

- Number of streams, entries or trackers of any prefetcher (L1 Stream, L1 Stride, L1 Region, L2 Stream, L2 Up/Down): not stated.
- Whether a prefetcher is trained by loads only or by stores too: not stated. The texts say "memory access" or "data access".
- Whether a prefetcher is trained by every access or only by cache misses: not stated.
- Whether L1 Stream, L2 Stream and L2 Up/Down track by instruction address or by memory address: not stated. Only L1 Stride ("individual instructions") and L1 Region ("a given instruction") are tied to instructions.
- Whether any prefetcher crosses a 4 KiB page boundary, and what stops it there: not stated.
- Any effect of 2 MiB or 1 GiB pages on prefetching: not stated.
- Prefetch distance, degree, or the number of lines fetched ahead: not stated.
- The largest stride of L1 Stride, and the size of the "localized region" of L1 Region: not stated.
- How many accesses a prefetcher needs before it starts: not stated.
- Prefetch throttling, or any feedback that reduces prefetching: not stated.
- Interaction or priority between the prefetchers: not stated.
- Whether a hardware prefetch is dropped or delayed when all MAB entries are in use: not stated.
- Whether Zen 4 has L2 prefetchers beyond L2 Stream and L2 Up/Down: not stated in vendor text. The secondary source names three more.
- The meaning of the reserved bit 4 of MSR C000_0108: not stated.
- How the two SMT threads share the prefetcher state: not stated.
- The Zen 1 and Zen 2 guides have no data prefetcher list at all. So they add nothing.

### B. L1 data cache and way predictor

- The linear address bits that feed the utag hash: not stated in any of the five guides.
- The width of the utag in bits: not stated.
- The penalty in cycles of a utag conflict between two addresses that do not alias: not stated. The text says only that the other line is "marked invalid in the utag" and is "not accessible".
- For true linear aliasing the text says the latency "will generally be no larger than that of an L2 cache hit". It gives no number for the case of several aliased accesses in flight.
- Whether a store uses the utag to find its way, or the full tag: not stated. The first paragraph names loads only.
- Whether a line brought in by a hardware prefetch gets the utag of the prefetch address: not stated.
- The replacement policy of the L1 data cache: not stated. The guide states "least recently-used" only for the L1 instruction cache.

### C. Store-to-load forwarding and memory dependence

- What the core does when a load matches an older store in bits 11:0 and differs in bits 47:12: not stated. The guide gives the rule and an advice. It names no stall, no replay and no flush.
- Any penalty in cycles for a failed forwarding, a false match or a store-to-load conflict: not stated.
- The latency in cycles of a forwarded load: not stated.
- The term "4K aliasing": does not occur.
- A memory dependence predictor in the Zen 4 guide: not described. The guide has no word on such a predictor.
- The structure, size, index or training of Predictive Store Forwarding: not stated. The architecture manual says only that it "predicts the relationship between loads and stores based on past behavior".
- Whether a load waits for older stores whose address is not yet known: not stated for Zen 4. The architecture manual states the rule only for the case that SSBD is set.
- Whether event PMCx024 counts the false-match case of C.3: not stated. Its text names the partial overlap as the most common case.

### D. Load-store unit

- How the 24 MAB entries are split between demand misses and hardware prefetches: not stated.
- Whether one MAB entry serves several loads to the same line: stated only through the sample bit DcMissNoMabAlloc ("hit on an already allocated MAB").
- The watermark values for the load queue and for the "Memory Request Buffers" with two threads: not stated.
- Whether "Memory Request Buffers" in Table 4 means the MAB: not stated.
- The store commit rate, and the size of the "Retired Store Buffer" that Figure 7 shows: not stated.
- The number of write-combining buffers is stated ("eight different 64B cache lines", section 2.13.4). It was not quoted above, because the loop does not use write-combining memory.

### E. L2 and L3

- A step-by-step description of the data miss path (L1, MAB, L2, L3, DRAM): not stated. The pieces are the label "L2 requests" in Figure 7, the L3 text of E.2 and the event names of E.8.
- Whether a miss request goes to the L3 or to memory in parallel with the L2 lookup: not stated.
- The latency of a load served from DRAM: not stated.
- The L3 size of the EPYC 9654: not stated in the register reference (reset value "XXXXh"). The guide says "up to 32-MB".
- Whether a hardware prefetch can bring a line from DRAM straight into the L1 data cache: not stated in the guide. Event PMCx05A has data source bits for DRAM [G.9], and the reference does not comment on it.
- The replacement policy of the L2 and of the L3: not stated.

### F. Prefetch control registers

- MSR C001_1020, MSR C001_1022 and MSR C001_102B: not documented in PPR-B1 or PPR-B2.
- The value that the BIOS writes to MSR C000_0108 on a given machine: not stated. The reset value 0 is the value before firmware runs.
- When a write to MSR C000_0108 takes effect, and whether it clears the prefetcher state: not stated.
- Any register that sets a prefetch distance or a prefetch strength: none documented.
- Which Zen 4 products are the "server variants" that have the register: not stated in the guide. PPR-B1 gives the CPUID bit PrefetchCtlMsr with reset value 1 for Family 19h Model 11h.

### G. Events

- The names of the single unit mask bits of PMCx070, PMCx071 and PMCx072: not stated in PPR rev 0.53 or rev 0.47. Only the values 1Fh, E0h and FFh are given.
- The meaning of the lone word "L2Stream" in the field text of PMCx071 and PMCx072: not stated.
- A text for bit 2 (PrefetchL2Cmd) of PMCx060: none.
- A definition of "demand" for PMCx043: none.
- Which prefetchers PMCx05A covers: not stated.
- A unit mask for PMCx035: none. All eight bits are reserved.
- Whether PMCx041, PMCx043 and PMCx05A are speculative events: not stated per event.
- Which unit mask fields are undisclosed: not stated. The reference says only "Some UnitMask fields are not disclosed" [G.0].
- An event that counts way-predictor (utag) misses or conflicts: none found.
- An event that counts misaligned stores: none found.
- An event that counts bank conflicts: none found.

### H. Stack and alignment

- Stack alignment, red zone or placement of stack arrays in the Zen 4 guide: not stated.
- A number of cycles for an operation that crosses a 4 Kbyte boundary: not stated ("additional significant penalties").
- Any effect of the distance of data from a page boundary, when no operation crosses the boundary: not stated.
- Any interaction between a store and a load that share a page but not an address: not stated, apart from the forwarding rule on bits 11:0.

### Documents that were not read

- PPR 55901 revision 0.25 (October 6, 2022): not obtained. It may print the single-bit names of PMCx070 to PMCx072.
- The older guides that SOG4 lists as related, 40546 (Family 10h and 12h) and 47414 (Family 15h): not read. They describe older cores. They are not in the public list of the AMD portal.
- AMD64 Architecture Programmer's Manual volumes 3, 4 and 5: not read.
- An AMD paper on Predictive Store Forwarding: none is in the public list of the AMD portal. No other place was searched. Such a paper may describe the predictor of C.8.
- The AMD white paper on speculation that is in the portal list [WP] was searched. It has no statement on forwarding or on a predictor between loads and stores.
- The BIOS documentation of the server: not read. It decides which prefetchers are on after boot.
- Conference slides and web articles: not used.
