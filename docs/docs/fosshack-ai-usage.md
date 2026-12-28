# **FOSS Hack AI usage policy**

**AI can support your work. It cannot make your decisions. You should be able to explain and defend everything you submit.**

You may use AI tools throughout the hackathon if you disclose where, when and how you used them. These guidelines are for FOSS Hack and other supported hackathons.

Check your partner project's or organisation's AI guidelines before you start. Where they differ from this policy, theirs apply. The disclosure and privacy rules here remain the minimum for every submission.

## **Guiding principles**

1. **Don’t put out slop**. A ridiculous amount of human cognitive capacity is being spent to decipher whether or not a piece of knowledge work \- text, image, video, audio \- is wholly AI-generated. We don’t want to increase this cognitive burden, and we don’t want to burn the trust and faith that the partner projects and organisations have put in us.
2. **Work with it, don’t make it work instead of you**. AI usage is fully permitted and encouraged as a productivity tool. That said, we strongly encourage participants not to outsource the entire project to AI. Hackathons are meant to build your own skills and judgment; the value is in your understanding of what you built, not in how much AI wrote for you.
3. **Transparency should be non-negotiable**. If AI touched a piece of work, say so. Mention through documentation where and when it was used. Check [mandatory disclosure](#mandatory-disclosure) for how you can mention AI usage.
4. **Don't submit unreviewed AI output.** Nobody should have to play detective to see if you read what you sent.
5. **Data doesn’t belong to us.** Never run any personally identifiable information or documents with sensitive data \- emails, documents, conversations through AI.
6. Always review, test, and understand any code or content AI gives you before shipping it. AI-generated code can be subtly wrong, insecure, or based on outdated APIs. You are responsible for what’s in your repo, regardless of who (or what) wrote it. **AI should assist; it doesn't get to decide**
7. **Take your time**. One quality submission is better than AI-generated mass submissions. We will look at your work throughout the hackathon rather than focusing on the final result.
8. **Talk to real people**. Get stakeholders involved. Document findings and work on real-world implications.
9. Do not use AI to write or auto-send emails, issues, pull request descriptions, review replies or chat messages to maintainers, mentors, organisers or other participants.

## **Mandatory Disclosure**

Add `AI_USAGE.md` to the root of your repository. Refer to the [template](#1-template-ai_usagemd) below. State:

- **Which** AI tools and models you used. For paid versions, include credits consumed, if shown.
- **When** you used them: project stage or approximate date.
- **Where** you used them: files, features or components. If AI was used in every file, say "whole project".
- **How** you used them, and what you changed, rejected or verified.
- **What** was made with minimal or no AI.
- Whether the outpost is AI-generated, AI-assisted, or used for basic autocomplete.

If you used no AI, include the file and say so. This disclosure does not replace a privacy policy or any legal duties that apply to your project.

## **Rules by type of work**

### **Code**

- Participants are welcome to use AI tools throughout the hackathon, unless otherwise specified on the partner projects or partner organisation pages. AI can be used for coding frontend and backend, debugging, research, design, or document writing if needed for the hackathon.
- Every team must add a file named `AI_USAGE.md` to the root of their GitHub project repository. Refer to the [mandatory disclosure](#mandatory-disclosure) section.
- Prompt Logs Are Required. Teams must also push the prompts they used to instruct AI tools for coding into their repo, in a folder called /prompts (or appended to `AI_USAGE.md` if the log is short). This should include the actual prompt text sent to the AI, not just a summary. All AI tools used should be able to provide a prompt list to be saved in the folder/file. Example: /prompts/backend-payments.md

### **Design**

**You may use AI to:**

- structure information architecture, user flows, edge cases or interview scripts
- generate initial drafts for onboarding copy and documentation, provided a human refines them for product fit.
- check colour contrast, typography hierarchy or inclusive language

**You may not:**

- submit UI screens, logos or pitch decks generated completely through prompts with minimal human iteration
- upload proprietary third-party assets, private user data or material without an open licence to public AI platforms

If AI contributed to a design, include early sketches, earlier versions or a short note on what you changed and why.

### **Research and writing**

- For articles, papers and reports, add an AI use statement after the conclusion naming the tool and what it did. Example: "Grammarly and ChatGPT were used for grammar and formatting of sections 2–4. All research, analysis and writing are the authors' own."
- For data research:
    - use only publicly available data with AI tools, and never personal data, even if it is public
    - use AI to help spot trends if useful, but verify them and draw your own conclusions
    - document any AI used to collect, create, process or analyse the dataset

### **Translations, transcriptions and subtitles**

Do not use AI or machine translation to translate, transcribe, subtitle or caption language material you submit, even for a first draft or checking. This applies even if you disclose it and a person edits the output.

**The ban covers:**

- LLM chatbots and assistants, such as ChatGPT, Claude, Gemini and Copilot
- machine translation services, such as Google Translate, DeepL, Microsoft Translator, [IndicTrans](https://ai4bharat.iitm.ac.in/areas/model/NMT/IndicTrans2/) and [Bhashini](https://bhashini.gov.in/)
- speech recognition and auto-captioning, such as Whisper and YouTube or Google Meet auto-captions
- "translate", "auto-subtitle" or "rewrite" features in other tools, when used on this material
- AI back-translation, checking or "improvement" of a human translation
- synthetic speech or voice cloning of a speaker

**The ban does not cover:**

- disclosed grammar help on your own research writing
- captions or other assistive technology you use personally for accessibility
- building a translation, speech or captioning tool as your project

**If the policy isn't followed**

Honest disclosure of permitted AI use will not count against you. If disclosure is missing or incomplete, we will first ask you to fix it by a set deadline. Deliberate concealment, or exposing personal data, may lead to disqualification.

## Misc

### 1. **Template: `AI_USAGE.md`**

```
# AI Usage Disclosure

## Tools used

| Tool and model | Free or paid | Credits used, if paid |
|---|---|---|
| [name, version] | [free/paid] | [amount or not shown] |

## Where, when and how we used AI

| File or feature | Stage or date | Tool | What AI did | What we changed or checked |
|---|---|---|---|---|
| /src/api/bookings.ts | Day 2, backend | [tool] | Scaffolded endpoints | Rewrote validation after tests found overlapping bookings |

## Made with minimal or no AI

- [file or component]

## AI-generated content in this project

- [text, image, audio or video, and where it is labelled]

## Prompt log

See /prompts. This log is [complete/partial].

## AI in the product

[Not used / See "AI in this product" in README.md]
```

### 2. **Template: README section/other documentation**

```
## AI in this product

- Model, version and provider:
- Hosted or self-run:
- Features that use it:
- What happens if it fails or is wrong:
- User data sent to the model:
- Data removed before sending:
- Where data is processed and stored:
- How long it is kept, and who can access it:
- Provider plan or tier:
- Used for training or human review? (yes/no/unknown):
- Link to provider terms:
- How users consent, opt out and delete data:
- Known limits and biases, and how we tested it:
- Must not be used for:
```

## **Credits**

The code disclosure section is adapted from the [Interledger hackathon AI policy](https://interledger.org/hackathon/ai-policy/), used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes were made.
