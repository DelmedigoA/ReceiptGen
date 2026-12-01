# ReceiptGen: where to share it

Research-only report. No posts, comments, DMs, signups, or outreach were made.
Research date: 2026-11-30. Community rules change; re-check before posting.

## Read this first: the repo is not promotion-ready

Verified against GitHub on 2026-11-30:

- **No license.** GitHub reports `license: null`; there is no `LICENSE` file and
  no license field in `pyproject.toml`.
- **No repository description and no topics.**
- **0 stars, 0 forks, 0 open issues.**
- **No PyPI release, hosted demo, screenshots, or dataset release.**

Fix these before spending a community's attention:

1. Add an OSI license (MIT or Apache-2.0). This is a hard blocker for Hugging
   Face, Kaggle, awesome lists, and company use.
2. Add a GitHub description and topics: `ocr`, `synthetic-data`, `receipt`,
   `document-ai`, `hebrew`, `rtl`, `dataset-generation`, `computer-vision`.
3. Add two or three sample receipt images and a short GIF to the README.
4. Publish to PyPI so `pip install receiptgen` works.
5. Publish a small sample dataset (100-1,000 receipts + JSON) to Hugging Face,
   and a Space demo.
6. Add a "who is this for" section and a 30-second quickstart.

Most of these communities remove low-effort project drops. A licensed repo with
a demo or dataset is the difference between "show and tell" and "spam".

## Tier 1: best fit

| Place | URL | Why it fits | Rules / status | Angle |
| --- | --- | --- | --- | --- |
| Hugging Face Hub + Show & Tell | https://huggingface.co/datasets and https://discuss.huggingface.co/c/show-and-tell/65 | The output is a dataset; Show & Tell is explicitly for projects, Spaces, and datasets | Active; dataset card expected | "Synthetic Israeli supermarket receipts (images + JSON) for OCR" |
| r/datasets | https://www.reddit.com/r/datasets/ | ~225k data scientists and dataset curators | Self-promotion allowed with clear disclosure; no spam | Dataset release with license, count, and a baseline |
| r/MachineLearning | https://www.reddit.com/r/MachineLearning/ | ~3M ML researchers and practitioners | Self-promotion only in the monthly Self-Promotion Thread | Technical post on Hebrew/RTL OCR data |
| r/coolgithubprojects | https://www.reddit.com/r/coolgithubprojects/ | ~139k GitHub project enthusiasts | Project-focused; verify current rules | `[Project] ReceiptGen - synthetic receipts for OCR` |
| Hacker News - Show HN | https://news.ycombinator.com/show | Large technical audience | Must be something you made; no landing pages; participate in comments | "Show HN: Synthetic Israeli receipts for OCR training" |
| Awesome OCR Resources | https://github.com/ZumingHuang/awesome-ocr-resources | Active OCR list, ~446 stars | PR; follow contributing guide | Add under datasets or tools |
| Awesome Document OCR | https://github.com/k-arvanitis/awesome-document-ocr | Active, niche document-AI list | PR; follow contributing guide | Add as a synthetic data generator |
| Awesome Open Source Israel | https://github.com/lirantal/awesome-opensource-israel | Israeli developer audience, ~441 stars | PR; follow contributing guide | Add under projects |
| Awesome Synthetic Data | https://github.com/statice/awesome-synthetic-data | Synthetic-data audience, ~274 stars | PR; last updated 2024, stale | Add under tools |

Do not count on `vinta/awesome-python` (https://github.com/vinta/awesome-python).
It is huge and very selective; a niche receipt generator is likely to be
rejected until it has real adoption.

## Tier 2: worth trying after the repo is polished

| Place | URL | Why it fits | Rules / status | Angle |
| --- | --- | --- | --- | --- |
| Hugging Face Discord | https://huggingface.co/discord-community | `#document-ai` and `#ocr` channels, if they still exist | Verify channel names and rules after joining | Short demo and dataset link |
| Kaggle | https://www.kaggle.com/datasets and https://www.kaggle.com/discussions/accomplishments | Dataset hosting and a designated sharing forum | Verify current Accomplishments rules | Publish a dataset, then a technical write-up |
| r/Python | https://www.reddit.com/r/Python/ | Large Python audience | Showcase flair, text post; strict anti-promo | Use the monthly Showcase Thread |
| Dev.to | https://dev.to | Developer content audience | `#showdev`; substance required | "Building a synthetic receipt generator with Python" |
| PyCoder's Weekly | https://pycoders.com/submissions | Curated Python newsletter | Submission form; not guaranteed | Two-sentence project pitch |
| Python Weekly | https://www.pythonweekly.com | Curated Python newsletter | Submission form; not guaranteed | Same pitch |
| Python Israel (Facebook) | https://www.facebook.com/groups/pythonisraelgroup/ | Israeli Python developers; public group | Check group rules with admins | Hebrew/English project intro |
| MDLI (Telegram) | https://t.me/MDLI | Israeli ML community | Verify whether it is a group or channel and its rules | Hebrew/English OCR data post |
| LinkedIn | https://www.linkedin.com | Israeli dev, ML, and fintech reach | Personal post; disclose authorship | Hebrew/English project post |

Low fit: `r/selfhosted` (the project is older than its 3-month new-project
window, and it is not a hosted service), Product Hunt (consumer/visual bias),
Lobsters (invite-only, small), `r/indiehackers` (one self-promo post with flair,
but a product/business audience), `r/Paperlessngx` and `r/OCR_Tech` (small or
unverified rules).

## Avoid

| Place | Reason |
| --- | --- |
| r/Accounting | Explicit rule: no self-promotion, advertising, or solicitations |
| r/Israel | Self-promotion is strictly forbidden without moderator permission |
| r/n8n | New rules ban self-promotion and advertising |
| r/IsraelTechJobs | Job board, not a project-sharing community |
| r/smallbusiness | Main feed is for questions only; promo posts are removed |
| r/Bookkeeping | Not a project-sharing venue; check rules before even commenting |
| r/opensource | Reported AI-project ban (October 2026); verify before considering |
| r/SaaS and r/Entrepreneur | Wrong audience for a public Python CLI |
| r/hebrew | Language-learning community, not a tool-sharing venue |
| Lobsters, Papers with Code, OCR-D Gitter, YData Slack | Invite-only, not a sharing platform, or possibly inactive |

Also skip `VictorAtPL/awesome-receipt-data-extraction` (archived in 2023) and
`ym-xu/awesome-document-understanding-datasets` (could not verify it exists).

## Recommended sequence

1. License, README samples, description, topics, PyPI release.
2. Publish a small dataset and a Space demo on Hugging Face.
3. Share in Hugging Face Show & Tell and r/datasets. Different text for each.
4. Submit PRs to the OCR, document-OCR, Israeli OSS, and synthetic-data lists.
5. Post in the r/MachineLearning monthly thread and r/coolgithubprojects.
6. Try the local channels: Python Israel, LinkedIn, MDLI.
7. Only after a polished demo, consider Show HN. Product Hunt is optional.

## Rules of engagement

- Read the current rules in each community before posting.
- Disclose authorship in the first line.
- Lead with the dataset, demo, or technical finding; the repo link comes second.
- Do not paste identical text across communities.
- Do not ask for votes or use alt accounts.
- Reply to comments; a drive-by post is treated as spam.
- Never post in an off-topic community just because it is large.

## Verification notes

Verified on 2026-11-30:

- GitHub metadata: no license, no description, no topics, 0 stars, 0 forks.
- r/Accounting rules: no self-promotion or advertising.
- r/Israel rules: self-promotion forbidden without moderator permission.
- r/n8n rules: no self-promotion or advertising.
- r/MachineLearning: self-promotion only in the monthly thread.
- r/datasets: self-promotion allowed with disclosure; no spam.
- r/selfhosted: new projects younger than three months use the weekly megathread.
- r/Python: project posts use a Showcase flair and a text post.
- Hugging Face Show & Tell: active category for Spaces, models, and datasets.
- Awesome-list status: `vinta/awesome-python` active and selective;
  `ZumingHuang/awesome-ocr-resources` active; `k-arvanitis/awesome-document-ocr`
  active; `lirantal/awesome-opensource-israel` active;
  `statice/awesome-synthetic-data` stale; `VictorAtPL/awesome-receipt-data-extraction`
  archived.

Unverified or likely to change:

- Exact Hugging Face Discord channel names.
- Kaggle Accomplishments rules.
- Facebook and Telegram group rules.
- Current r/coolgithubprojects, r/indiehackers, r/IsraeliStartups, and
  r/Paperlessngx rules.
- r/opensource AI-project ban details.

The three research agents ran on `openrouter/inclusionai/ling-3.0-flash`.
Several of their claims were corrected here: the license is not MIT; r/Accounting,
r/Israel, and r/n8n ban promotion; r/IsraelTechJobs is jobs-only; the canonical
Awesome Python URL is `vinta/awesome-python`; the receipt awesome list is
archived; and the r/MachineLearning thread is monthly, not weekly.
