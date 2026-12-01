# Independent receipt-layout trial

A fresh agent received a separate repository copy, the receipt-layouts skill,
and one reference from train row 6 (zero-based) of
[`docjay131/receipts-ocr-dataset`](https://huggingface.co/datasets/docjay131/receipts-ocr-dataset).
Its handoff contained no earlier imitation chats.

The reference shows an unpaid table-service check with right-aligned order
and server details, dashed rules, a balance due, and three suggested tip
rates. The agent inferred pre-tax gratuity by checking the printed amounts,
measured section starts and glyphs against paper width, and first built a
flat draft. It used an opt-in restaurant preset with fictional store, address,
server, and order data. It then rendered the photographed version at fixed
seed 6 with three line items.

## Where the workflow needed more detail

- **Reference scope.** The layout map called for multiple images while the
  trial supplied a single target. The map now reserves contact-sheet discovery
  for choosing a family. The agent measured the visible paper at the header,
  items, and gratuity sections because the photo cropped the bottom edge.
- **Integrity checks.** The helper in the trial snapshot could produce null
  source, asset, and reference digests. Both checkouts fixed hashing and
  repeated fresh-process replay. A one-byte change to a copied source archive
  now stops verification before rendering. The skill calls for checking the
  digests and exercising this failure path when changing the helper.
- **Typography.** The first draft relied on Share Tech Mono. Visual review
  called for a monospaced thermal-printer face. The agent cropped the same
  areas at equal paper width and compared five alternatives against the first
  draft. The skill now makes glyph shape, pitch, and weight part of the
  detailed comparison and calls for recording the font's redistribution
  license.
- **Replay tools.** The two checkouts resolved different installed versions
  of uv. The recipe identifies the version that generated each candidate.
  The skill now points to that value when reproducing a saved bundle.

## Rerun and result

The revised draft used Till Check Mono, a fixed-pitch thermal face derived
from Till Mono v2.1.1 with an unslashed zero. Enlarged crops show slightly
squarer letter corners than the reference. The exact typeface bytes, source,
and license are in the replay archive. [Till Mono release](https://github.com/thijsvos/till-fonts/releases/tag/v2.1.1)

The revised and first drafts had byte-identical order JSON and matching
827 × 1103 image dimensions. The agent verified the revised image pixels and
complete receipt data from a fresh locked environment. Across twelve
consecutive seeds the new family produced two to six line items and checks
from five fictional merchants. Three unseeded runs produced distinct orders.
Changing the tabletop or disabling the camera pass preserved structured
order data at a fixed seed. The isolated checkout passed all 138 tests.

The [approved bundle](../../../../assets/imitations/restaurant/README.md)
includes the independent preset's source, replay settings, and instructions
for generating varied orders.
